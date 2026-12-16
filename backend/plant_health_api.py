"""Experimental plant health inference from six sensor readings."""
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

router = APIRouter()
MODEL_PATH = Path(__file__).resolve().parents[1] / "plant_health/models/experimental.joblib"


class PlantReadings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    temperature_c: float
    humidity_percent: float = Field(ge=0, le=100)
    soil_moisture_percent: float = Field(ge=0, le=100)
    soil_ph: float = Field(ge=0, le=14)
    nutrient_level: float
    light_intensity_lux: float = Field(ge=0)


class PlantHealthRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: PlantReadings


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(MODEL_PATH)


@router.post("/assessments/plant-health", tags=["Plant health"])
def assess_plant_health(payload: PlantHealthRequest):
    """Experimental binary health screening. The SVM score is a decision margin."""
    try:
        bundle = load_model()
    except (OSError, ImportError, ValueError, EOFError) as exc:
        raise HTTPException(503, "Plant health model unavailable") from exc

    readings = payload.answers
    row = pd.DataFrame([{
        "Temperature_C": readings.temperature_c,
        "Humidity_%": readings.humidity_percent,
        "Soil_Moisture_%": readings.soil_moisture_percent,
        "Soil_pH": readings.soil_ph,
        "Nutrient_Level": readings.nutrient_level,
        "Light_Intensity_lux": readings.light_intensity_lux,
    }])
    score = float(bundle["model"].decision_function(row[bundle["features"]])[0])
    threshold = bundle["threshold"]
    unhealthy = score >= threshold
    return {
        "model": bundle["name"],
        "health_status": 0 if unhealthy else 1,
        "label": "Unhealthy" if unhealthy else "Healthy",
        "decision_score": score,
        "threshold": threshold,
        "experimental": True,
        "nutrient_deficiency_cause": None,
    }
