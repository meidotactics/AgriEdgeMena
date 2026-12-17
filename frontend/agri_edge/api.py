"""Minimal API client for Agri-Edge backend (disease prediction)."""
from __future__ import annotations

import os
from typing import Any

import requests

DEFAULT_API_BASE_URL = "http://127.0.0.1:8000"
SUPPORTED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
CLASS_NAMES = ("Healthy", "Late Blight", "Leaf Mold")


def get_api_base_url() -> str:
    base = os.environ.get("AGRIEDGE_API_BASE_URL", DEFAULT_API_BASE_URL).strip()
    return base.rstrip("/") or DEFAULT_API_BASE_URL


def _guess_content_type(name: str) -> str:
    lower = (name or "").lower()
    if lower.endswith(".png"):
        return "image/png"
    if lower.endswith(".webp"):
        return "image/webp"
    return "image/jpeg"


def validate_image_bytes(data: bytes, name: str = "") -> list[str]:
    errors: list[str] = []
    if not data:
        errors.append("empty")
        return errors
    if len(data) > MAX_IMAGE_BYTES:
        errors.append("too_large")
    lower = (name or "").lower()
    if lower:
        if not any(lower.endswith(ext) for ext in SUPPORTED_EXTENSIONS):
            errors.append("bad_type")
    # verify image and pixel count
    try:
        from io import BytesIO
        from PIL import Image

        with Image.open(BytesIO(data)) as img:
            fmt = (img.format or "").upper()
            if fmt not in {"JPEG", "PNG", "WEBP"}:
                errors.append("bad_type")
            width, height = img.size
            if width * height > MAX_IMAGE_PIXELS:
                errors.append("too_many_pixels")
            img.verify()
    except Exception:
        if "bad_type" not in errors:
            errors.append("invalid_image")
    # dedupe while preserving order
    seen = set()
    out = []
    for e in errors:
        if e not in seen:
            seen.add(e)
            out.append(e)
    return out


def predict_disease(image_bytes: bytes, filename: str = "leaf.jpg", content_type: str | None = None, timeout: float = 30.0) -> dict[str, Any]:
    url = get_api_base_url() + "/predict"
    ctype = content_type or _guess_content_type(filename)
    files = {"file": (filename or "leaf.jpg", image_bytes, ctype)}
    resp = requests.post(url, files=files, timeout=timeout)
    if resp.status_code >= 400:
        detail = None
        try:
            body = resp.json()
            if isinstance(body, dict):
                detail = body.get("detail")
        except Exception:
            detail = resp.text.strip() or None
        msg = detail if isinstance(detail, str) and detail else f"HTTP {resp.status_code}"
        raise RuntimeError(msg)
    try:
        body = resp.json()
    except Exception as exc:
        raise RuntimeError("Malformed JSON response from prediction API.") from exc
    if not isinstance(body, dict):
        raise RuntimeError("Malformed prediction response.")
    required = {"model", "run", "class_id", "class_name", "confidence", "probabilities"}
    missing = required - set(body.keys())
    if missing:
        raise RuntimeError("Prediction response missing required fields.")
    probs = body.get("probabilities")
    if not isinstance(probs, dict):
        raise RuntimeError("Prediction response has invalid probabilities.")
    for name in CLASS_NAMES:
        if name not in probs:
            raise RuntimeError("Prediction response missing class probabilities.")
    if not isinstance(body.get("class_name"), str) or body.get("class_name") not in CLASS_NAMES:
        # keep tolerant but clear
        pass
    try:
        float(body.get("confidence"))
    except Exception as exc:
        raise RuntimeError("Prediction response has invalid confidence.") from exc
    return body

WATERING_QUESTIONS_PATH = "/assessments/watering/questions"
WATERING_ASSESS_PATH = "/assessments/watering"

# Frontend answer value -> backend enum value (stable codes). Identity where same.
_WATERING_VALUE_MAP = {
    "C01": {"other": "other_crop", "unsure": "not_sure"},
    "C02": {"greenhouse": "soil_greenhouse", "container": "soil_container", "hydroponic": "hydroponic_soilless", "unsure": "not_sure"},
    "C03": {"fruiting": "fruiting_ripening", "unsure": "not_sure"},
    "C04": {"mixed": "mixed_other", "unsure": "not_sure"},
    "W01": {"slight": "slightly_moist", "adequate": "adequately_moist", "saturated": "very_wet_saturated", "unknown": "not_sure"},
    "W02": {"below": "below_surface_near_roots", "surface": "surface_only", "unknown": "not_sure"},
    "W03": {"standing": "standing_water", "unsure": "not_sure"},
    "W04": {"unsure": "not_sure"},
    "W05": {"midday": "midday_recovers", "persistent": "persistent_all_day", "unsure": "not_sure"},
    "W06": {"24h": "within_24_hours", "1_2d": "one_to_two_days", "3_4d": "three_to_four_days", "5d_plus": "five_or_more_days", "unsure": "not_sure"},
    "W07": {"not_reached": "did_not_reach_soil", "unsure": "not_sure"},
    "W08": {"manual": "manual_hose", "unsure": "not_sure"},
    "W09": {"cold": "lt_15", "mild": "15_24", "warm": "25_29", "hot": "30_34", "very_hot": "35_plus", "unsure": "not_sure"},
    "W10": {"unsure": "not_sure"},
    "W11": {"full": "full_direct_sun", "partial": "partial_shade", "shade": "mostly_shade", "unsure": "not_sure"},
    "W12": {"unsure": "not_sure"},
    "W13": {"unsure": "not_sure"},
    "W14": {"blocked": "blocked_or_uneven", "none": "no_obvious_issue", "unsure": "not_sure"},
    "W15": {"rapid": "rapid_decline", "lesions": "dark_lesions", "stem": "stem_damage", "several": "nearby_plants_affected", "none": "none_observed", "unsure": "not_sure"},
}

WATERING_QUESTION_CODES = ("C01", "C02", "C03", "C04", "W01", "W02", "W03", "W04", "W05", "W06", "W07", "W08", "W09", "W10", "W11", "W12", "W13", "W14", "W15")


def map_watering_value(code: str, value: Any) -> Any:
    mapping = _WATERING_VALUE_MAP.get(code, {})
    if isinstance(value, list):
        return [mapping.get(v, v) for v in value]
    return mapping.get(value, value)


def is_watering_question_active(code: str, answers: dict[str, Any]) -> bool:
    """Return whether a watering question is active per canonical backend contract.

    Visibility must match backend metadata/evaluation:
    - W05: active when W04 in {mild, severe}
    - W07: active when C02 in {open_field, soil_container}
    - W14: active when W01 == dry AND W06 in {24h, 1_2d}
    Other questions are active by default.
    """
    if code == "W05":
        return answers.get("W04") in ("mild", "severe")
    if code == "W07":
        return answers.get("C02") in ("open_field", "container")
    if code == "W14":
        return answers.get("W01") == "dry" and answers.get("W06") in ("24h", "1_2d")
    return True


def build_watering_answers(frontend_answers: dict[str, Any]) -> dict[str, Any]:
    """Map frontend questionnaire answers to backend watering contract.

    Only includes known watering codes that are currently active and present.
    Inactive conditional answers are excluded to avoid hidden-answer contradictions.
    """
    out: dict[str, Any] = {}
    for code in WATERING_QUESTION_CODES:
        if not is_watering_question_active(code, frontend_answers):
            continue
        if code not in frontend_answers:
            continue
        value = frontend_answers[code]
        if value is None:
            continue
        if isinstance(value, list) and len(value) == 0:
            continue
        out[code] = map_watering_value(code, value)
    return out


def get_watering_questions(timeout: float = 15.0) -> dict[str, Any]:
    url = get_api_base_url() + WATERING_QUESTIONS_PATH
    resp = requests.get(url, timeout=timeout)
    if resp.status_code >= 400:
        raise RuntimeError(_http_error_message(resp))
    try:
        body = resp.json()
    except Exception as exc:
        raise RuntimeError("Malformed JSON response from watering questions API.") from exc
    if not isinstance(body, dict) or not isinstance(body.get("questions"), list):
        raise RuntimeError("Malformed watering questions response.")
    return body


def _http_error_message(resp) -> str:
    detail = None
    try:
        body = resp.json()
        if isinstance(body, dict):
            detail = body.get("detail")
    except Exception:
        detail = resp.text.strip() or None
    if isinstance(detail, dict):
        msg = detail.get("message") or "Request failed."
        issues = detail.get("issues")
        if isinstance(issues, list) and issues:
            first = issues[0]
            if isinstance(first, dict):
                f = first.get("field") or "field"
                m = first.get("message") or first.get("code") or "invalid"
                return f"{msg} ({f}: {m})"
        return str(msg)
    if isinstance(detail, str) and detail:
        return detail
    return f"HTTP {resp.status_code}"


def assess_watering(answers: dict[str, Any], *, strict: bool = False, timeout: float = 30.0) -> dict[str, Any]:
    url = get_api_base_url() + WATERING_ASSESS_PATH
    resp = requests.post(url, json={"answers": answers, "strict": strict}, timeout=timeout)
    if resp.status_code >= 400:
        raise RuntimeError(_http_error_message(resp))
    try:
        body = resp.json()
    except Exception as exc:
        raise RuntimeError("Malformed JSON response from watering assessment API.") from exc
    if not isinstance(body, dict):
        raise RuntimeError("Malformed watering assessment response.")
    # backend.main returns the result directly; watering_api wraps it in metadata.
    if "result" not in body and "status_id" in body:
        body = {"result": body}
    result = body.get("result")
    if not isinstance(result, dict):
        raise RuntimeError("Watering assessment response missing result.")
    for key in ("status_id", "status", "title"):
        if key not in result:
            raise RuntimeError("Watering assessment response missing required result fields.")
    return body

# Stable bilingual form values mapped to the nutrient API's answer codes.
_NUTRIENT_VALUES = {
    "C01": _WATERING_VALUE_MAP["C01"], "C02": _WATERING_VALUE_MAP["C02"],
    "C03": _WATERING_VALUE_MAP["C03"], "C04": _WATERING_VALUE_MAP["C04"],
    "N01": {},
    "N02": {"older": "older_lower", "younger": "younger_upper"},
    "N03": {"green": "normal_green", "pale": "pale_green", "brown": "brown_gray",
            "purple": "purple_reddish", "mixed": "mixed_other"},
    "N04": {"whole": "whole_leaf", "edges": "edges_tips", "spots": "distinct_spots"},
    "N05": {"pale": "also_pale_yellow", "dark": "brown_dark", "normal": "normal_green"},
    "N06": {"scorched": "brown_dry_scorched"}, "N07": {"dry": "dry_brown"},
    "N08": {"curled": "curled_rolled", "distorted": "distorted_new_growth"},
    "N09": {"stunted": "slow_stunted"}, "N10": {"damaged": "damaged_discolored"},
    "N11": {"no": "none", "dark": "dark_spots", "fuzzy": "fuzzy_growth", "water": "water_soaked_patches"},
    "N12": {"few": "few_old_leaves", "many": "many_on_one_plant", "several": "several_plants"},
    "N13": {"gradual": "gradually_spreading", "rapid": "rapidly_worsening"},
    "N14": _WATERING_VALUE_MAP["W01"], "N15": {"good": "normal", "standing": "standing_water"},
    "N16": {"7d": "within_7_days", "8_30d": "8_to_30_days", "30d_plus": "over_30_days"},
    "N17": {"heavy": "heavy_application_or_spill", "crust": "white_crust"},
    "N18": {"ok": "suitable", "none": "not_sure"},
    "N19": {"not_understood": "results_unclear", "expert": "expert_reviewed"},
}


def build_nutrient_answers(answers: dict[str, Any]) -> dict[str, Any]:
    payload = {}
    for code, mapping in _NUTRIENT_VALUES.items():
        value = answers.get(code)
        if not value:
            continue
        if answers.get("N01") == "no" and ("N02" <= code <= "N08" or code >= "N16"):
            continue
        if code == "N05" and "yellow" not in answers.get("N03", []):
            continue
        values = value if isinstance(value, list) else [value]
        mapped = [mapping.get(v, "not_sure" if v == "unsure" else v) for v in values]
        payload[code] = mapped if code in {"N03", "N04", "N11", "N17"} else mapped[0]
    return payload


def assess_nutrients(answers: dict[str, Any], timeout: float = 30.0) -> dict[str, Any]:
    resp = requests.post(get_api_base_url() + "/assessments/nutrients",
                         json={"answers": answers}, timeout=timeout)
    if resp.status_code >= 400:
        raise RuntimeError(_http_error_message(resp))
    body = resp.json()
    result = body.get("result") if isinstance(body, dict) else None
    if not isinstance(result, dict) or not all(isinstance(result.get(k), str) for k in
            ("status_id", "title", "title_ar", "next_step", "next_step_ar")):
        raise RuntimeError("Malformed nutrient assessment response.")
    return body
