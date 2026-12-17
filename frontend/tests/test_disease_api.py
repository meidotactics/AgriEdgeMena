from io import BytesIO
from pathlib import Path
import sys

from PIL import Image
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agri_edge import api

APP = ROOT / "app.py"
ASSET = ROOT / "assets" / "leaf_sample.jpg"


def _click(at, key):
    [b for b in at.button if b.key == key][0].click().run()


def _image_bytes(fmt="JPEG", size=(64, 64), color=(90, 140, 80)):
    buf = BytesIO()
    Image.new("RGB", size, color).save(buf, format=fmt)
    return buf.getvalue()


def test_validate_image_bytes_accepts_jpeg_png_webp():
    assert api.validate_image_bytes(_image_bytes("JPEG"), "a.jpg") == []
    assert api.validate_image_bytes(_image_bytes("PNG"), "a.png") == []
    # WEBP support depends on Pillow build; skip if unavailable
    try:
        data = _image_bytes("WEBP")
    except Exception:
        data = None
    if data:
        assert api.validate_image_bytes(data, "a.webp") == []


def test_validate_image_bytes_rejects_bad_cases():
    assert "empty" in api.validate_image_bytes(b"", "x.jpg")
    assert "too_large" in api.validate_image_bytes(b"x" * (api.MAX_IMAGE_BYTES + 1), "x.jpg")
    assert "bad_type" in api.validate_image_bytes(_image_bytes("JPEG"), "x.gif")
    assert "invalid_image" in api.validate_image_bytes(b"not-an-image", "x.jpg")


def test_predict_disease_posts_multipart_and_parses_response(monkeypatch):
    captured = {}

    class Resp:
        status_code = 200
        def json(self):
            return {
                "model": "YOLO26n-cls",
                "run": "run_02",
                "class_id": 1,
                "class_name": "Late Blight",
                "confidence": 0.987654,
                "probabilities": {"Healthy": 0.01, "Late Blight": 0.987654, "Leaf Mold": 0.002346},
            }

    def fake_post(url, files=None, timeout=None):
        captured["url"] = url
        captured["files"] = files
        captured["timeout"] = timeout
        return Resp()

    monkeypatch.setattr(api.requests, "post", fake_post)
    body = api.predict_disease(b"fakejpg", filename="leaf.jpg", content_type="image/jpeg", timeout=12)

    assert captured["url"].endswith("/predict")
    assert captured["timeout"] == 12
    assert "file" in captured["files"]
    name, data, ctype = captured["files"]["file"]
    assert name == "leaf.jpg"
    assert data == b"fakejpg"
    assert ctype == "image/jpeg"
    assert body["class_name"] == "Late Blight"
    assert body["probabilities"]["Healthy"] == 0.01


def test_predict_disease_http_error(monkeypatch):
    class Resp:
        status_code = 415
        text = "Unsupported image type"
        def json(self):
            return {"detail": "Unsupported image type. Use JPEG, PNG, or WEBP."}

    monkeypatch.setattr(api.requests, "post", lambda *a, **k: Resp())
    try:
        api.predict_disease(b"x", filename="x.jpg")
    except RuntimeError as e:
        assert "Unsupported image type" in str(e)
    else:
        raise AssertionError("expected error")


def test_predict_disease_malformed_json(monkeypatch):
    class Resp:
        status_code = 200
        def json(self):
            raise ValueError("bad json")
    monkeypatch.setattr(api.requests, "post", lambda *a, **k: Resp())
    try:
        api.predict_disease(b"x", filename="x.jpg")
    except RuntimeError as e:
        assert "Malformed JSON" in str(e)
    else:
        raise AssertionError("expected error")


def test_predict_disease_missing_fields(monkeypatch):
    class Resp:
        status_code = 200
        def json(self):
            return {"class_name": "Healthy"}
    monkeypatch.setattr(api.requests, "post", lambda *a, **k: Resp())
    try:
        api.predict_disease(b"x", filename="x.jpg")
    except RuntimeError as e:
        assert "missing required fields" in str(e)
    else:
        raise AssertionError("expected error")


def _go_to_disease(lang="en"):
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    if lang == "ar":
        at.session_state["lang"] = "ar"
        at.run()
    for k, v in {"w_C01": "tomato", "w_C02": "open_field", "w_C03": "vegetative", "w_C04": "loamy"}.items():
        at.session_state[k] = v
    at.run()
    _click(at, "dock_ctx")
    assert at.session_state.page == "disease"
    return at


def _base_result(name="Late Blight", conf=0.987654):
    probs = {"Healthy": 0.001, "Late Blight": 0.002, "Leaf Mold": 0.003}
    probs[name] = conf
    # normalize rest roughly
    remaining = max(0.0, 1.0 - conf)
    others = [k for k in probs if k != name]
    for i, k in enumerate(others):
        probs[k] = remaining / len(others)
    return {
        "model": "YOLO26n-cls",
        "run": "run_02",
        "class_id": ["Healthy", "Late Blight", "Leaf Mold"].index(name),
        "class_name": name,
        "confidence": conf,
        "probabilities": probs,
    }


def test_disease_page_real_prediction_success(monkeypatch):
    result = _base_result("Late Blight", 0.987654)
    monkeypatch.setattr(api, "predict_disease", lambda *a, **k: result)
    at = _go_to_disease("en")
    at.session_state["photo"] = ASSET.read_bytes()
    at.session_state["photo_meta"] = {"name": "leaf_sample.jpg", "size": len(at.session_state["photo"])}
    at.session_state["photo_content_type"] = "image/jpeg"
    at.run()
    _click(at, "run_predict")
    assert not at.exception, at.exception
    assert at.session_state.disease_result["class_name"] == "Late Blight"
    html = " ".join(m.proto.body for m in at.get("html"))
    assert "Late Blight" in html
    assert "Classification confidence: 98.8%" in html
    assert "YOLO26n-cls" not in html
    _click(at, "dock_next")
    assert at.session_state.page == "watering"


def test_disease_page_renders_all_three_classes(monkeypatch):
    for name in ["Healthy", "Late Blight", "Leaf Mold"]:
        result = _base_result(name, 0.88)
        monkeypatch.setattr(api, "predict_disease", lambda *a, **k: result)
        at = _go_to_disease("en")
        at.session_state["photo"] = _image_bytes("JPEG")
        at.session_state["photo_meta"] = {"name": "leaf.jpg", "size": len(at.session_state["photo"])}
        at.session_state["photo_content_type"] = "image/jpeg"
        at.run()
        _click(at, "run_predict")
        assert not at.exception, at.exception
        html = " ".join(m.proto.body for m in at.get("html"))
        assert name in html
        assert "88.0%" in html


def test_disease_page_handles_api_error_and_retry(monkeypatch):
    calls = {"n": 0}
    def flaky(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("HTTP 500")
        return _base_result("Healthy", 0.91)
    monkeypatch.setattr(api, "predict_disease", flaky)
    at = _go_to_disease("en")
    at.session_state["photo"] = _image_bytes("JPEG")
    at.session_state["photo_meta"] = {"name": "leaf.jpg", "size": len(at.session_state["photo"])}
    at.session_state["photo_content_type"] = "image/jpeg"
    at.run()
    _click(at, "run_predict")
    assert at.session_state.disease_result is None
    assert at.session_state.disease_error
    # retry
    _click(at, "run_predict")
    assert at.session_state.disease_result["class_name"] == "Healthy"
    assert calls["n"] == 2


def test_disease_page_invalid_image_blocks_prediction(monkeypatch):
    called = {"n": 0}
    monkeypatch.setattr(api, "predict_disease", lambda *a, **k: called.__setitem__("n", called["n"] + 1))
    at = _go_to_disease("en")
    at.session_state["photo"] = b"not-an-image"
    at.session_state["photo_meta"] = {"name": "bad.jpg", "size": 12}
    at.session_state["photo_content_type"] = "image/jpeg"
    at.run()
    _click(at, "run_predict")
    assert called["n"] == 0
    assert at.session_state.disease_error
    assert at.session_state.disease_result is None


def test_disease_next_requires_prediction(monkeypatch):
    monkeypatch.setattr(api, "predict_disease", lambda *a, **k: _base_result("Leaf Mold", 0.77))
    at = _go_to_disease("en")
    at.session_state["photo"] = _image_bytes("JPEG")
    at.session_state["photo_meta"] = {"name": "leaf.jpg", "size": len(at.session_state["photo"])}
    at.session_state["photo_content_type"] = "image/jpeg"
    at.run()
    _click(at, "dock_next")
    # should not advance without prediction
    assert at.session_state.page == "disease"
    assert at.session_state.disease_error == "prediction_required"
