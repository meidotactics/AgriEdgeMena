from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Any

import torch
from fastapi import FastAPI, File, HTTPException, UploadFile
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel

from backend.nutrients_api import router as nutrients_router
from backend.agriedge import assess_watering
from backend.agriedge.knowledge import KnowledgeError
from vision.dataset import CLASS_NAMES, build_transforms
from vision.yolo_train import YOLOClassifier


# Project paths
ROOT_DIR = Path(__file__).resolve().parents[1]

WEIGHTS_PATH = (
    ROOT_DIR / "artifacts" / "yolo" / "run_02" / "best.pt"
)

# Initial upload limits (can be adjusted with the frontend team)
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

# Exact deterministic preprocessing used for YOLO evaluation
_, eval_transform = build_transforms(
    mean=(0.0, 0.0, 0.0),
    std=(1.0, 1.0, 1.0),
)


class WateringAssessmentRequest(BaseModel):
    """Answers keyed by the stable questionnaire codes (C01, C02, W01, ...)."""

    answers: dict[str, Any]


@asynccontextmanager
async def lifespan(app: FastAPI):

    if not WEIGHTS_PATH.is_file():
        raise RuntimeError(
            f"Model weights not found: {WEIGHTS_PATH}"
        )

    device = torch.device(
        "cuda" if torch.cuda.is_available() else "cpu"
    )

    # Rebuild the same architecture without downloading
    # ImageNet weights. The trained checkpoint supplies all weights.
    model = YOLOClassifier(
        pretrained=False,
        freeze_backbone=True
    )

    state_dict = torch.load(
        WEIGHTS_PATH,
        map_location="cpu",
        weights_only=True
    )

    model.load_state_dict(state_dict, strict=True)

    model.to(device)
    model.eval()

    app.state.model = model
    app.state.device = device
    app.state.inference_lock = Lock()

    print(f"YOLO run_02 loaded successfully on {device}")

    yield

    del app.state.model


app = FastAPI(
    title="Agri-Edge MENA Vision + Knowledge API",
    version="1.1.0",
    lifespan=lifespan
)


app.include_router(nutrients_router)


@app.get("/")
def home():
    return {
        "message": "Agri-Edge MENA Vision + Knowledge API",
        "model": "YOLO26n-cls",
        "run": "run_02",
        "endpoints": ["/health", "/predict", "/assessments/watering", "/assessments/nutrients", "/assessments/nutrients/questions"]
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "model_loaded": hasattr(app.state, "model"),
        "device": str(app.state.device)
    }


@app.post("/predict")
def predict(file: UploadFile = File(...)):

    # Read image without saving it to disk
    contents = file.file.read(MAX_IMAGE_BYTES + 1)

    if not contents:
        raise HTTPException(400, "Empty image file.")

    if len(contents) > MAX_IMAGE_BYTES:
        raise HTTPException(413, "Image exceeds the 10 MB limit.")

    # Validate and decode image
    try:
        with Image.open(BytesIO(contents)) as img:

            if img.format not in ALLOWED_FORMATS:
                raise HTTPException(
                    415,
                    "Only JPEG, PNG and WEBP images are supported."
                )

            if img.width * img.height > MAX_IMAGE_PIXELS:
                raise HTTPException(
                    413,
                    "Image dimensions are too large."
                )

            image = img.convert("RGB")

    except HTTPException:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "Invalid or unreadable image.")

    # Apply the same evaluation preprocessing as training
    image_tensor = eval_transform(image).unsqueeze(0)
    image_tensor = image_tensor.to(app.state.device)

    # Inference
    with app.state.inference_lock:
        with torch.inference_mode():
            logits = app.state.model(image_tensor)

            probabilities = torch.softmax(
                logits, dim=1
            )[0].cpu()

    predicted_id = int(probabilities.argmax().item())
    predicted_class = CLASS_NAMES[predicted_id]
    confidence = float(probabilities[predicted_id])

    return {
        "model": "YOLO26n-cls",
        "run": "run_02",
        "class_id": predicted_id,
        "class_name": predicted_class,
        "confidence": round(confidence, 6),
        "probabilities": {
            name: round(float(probabilities[i]), 6)
            for i, name in enumerate(CLASS_NAMES)
        }
    }


@app.post("/assessments/watering", tags=["Knowledge Base"])
def watering_assessment(payload: WateringAssessmentRequest):
    """Run the deterministic tomato watering rules against questionnaire answers.

    Invalid or missing answers are represented in the returned validation fields;
    the KB does not invent answers or irrigation quantities.
    """
    try:
        result = assess_watering(payload.answers)
    except KnowledgeError as exc:
        raise HTTPException(
            status_code=500,
            detail="Watering knowledge base could not be loaded."
        ) from exc

    return result.to_dict()
