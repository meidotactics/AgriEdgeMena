"""FastAPI routes for the tomato watering knowledge base.

Mount this router in backend/main.py with:
    from backend.watering_api import router as watering_router
    app.include_router(watering_router)
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .agriedge import assess_watering
from .agriedge.knowledge import KnowledgeError, load_knowledge
from .agriedge.questionnaires import InputValidationError, WATERING_FIELDS

router = APIRouter(prefix="/assessments", tags=["Assessments"])


class WateringAssessmentRequest(BaseModel):
    """Answers use the stable question codes C01-C04 and W01-W15."""

    answers: dict[str, Any] = Field(default_factory=dict)
    strict: bool = False


def _metadata() -> dict[str, Any]:
    try:
        module = load_knowledge().modules["watering"]
    except (KnowledgeError, KeyError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Watering knowledge base is unavailable or invalid.",
        ) from exc

    review_statuses = sorted({rule.review_status for rule in module.primary_rules})
    return {
        "module": "watering",
        "rule_version": module.rule_version,
        "scope": module.scope,
        "review_status": review_statuses[0] if len(review_statuses) == 1 else review_statuses,
        "requires_expert_review": any(
            status != "approved" for status in review_statuses
        ),
    }


@router.get("/watering/questions")
def get_watering_questions() -> dict[str, Any]:
    """Return the stable question codes and allowed choices for the frontend."""
    metadata = _metadata()
    questions = []
    for spec in WATERING_FIELDS:
        questions.append(
            {
                "code": spec.code,
                "field": spec.attr,
                "title": spec.title,
                "required": spec.required,
                "multiple": spec.multi,
                "options": [
                    {"value": member.value, "label": member.label}
                    for member in spec.enum
                ],
            }
        )

    return {
        **metadata,
        "questions": questions,
        "conditional_visibility": {
            "W05": {"when": {"W04": ["mild", "severe"]}},
            "W07": {"when": {"C02": ["open_field", "soil_container"]}},
            "W14": {
                "when": {
                    "W01": ["dry"],
                    "W06": ["within_24_hours", "one_to_two_days"],
                }
            },
        },
    }


@router.post("/watering")
def create_watering_assessment(
    payload: WateringAssessmentRequest,
) -> dict[str, Any]:
    """Evaluate a watering questionnaire without changing the disease /predict route."""
    try:
        result = assess_watering(payload.answers, strict=payload.strict)
    except InputValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Some answers are invalid or contradictory.",
                "issues": [asdict(issue) for issue in exc.issues],
            },
        ) from exc
    except (KnowledgeError, KeyError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Watering knowledge base is unavailable or invalid.",
        ) from exc

    return {
        **_metadata(),
        "result": result.to_dict(),
    }
