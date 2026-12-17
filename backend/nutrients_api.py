from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from backend.agriedge.nutrients import KB, VISIBILITY, assess_nutrients

router = APIRouter(prefix="/assessments", tags=["Assessments"])
META = dict(module="nutrients", rule_version="4.0.0", scope="soil-grown tomatoes",
            review_status="draft_pending_expert_review", requires_expert_review=True)


class NutrientRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answers: dict[str, Any]
    strict: bool = False


@router.get("/nutrients/questions")
def nutrient_questions():
    return dict(**META, questions=KB["questions"], conditional_visibility=VISIBILITY,
                required_when_symptomatic=["N02", "N04"])


@router.post("/nutrients")
def nutrient_assessment(payload: NutrientRequest):
    result = assess_nutrients(payload.answers)
    issues = result["missing_or_conflicting_fields"]
    if issues and payload.strict:
        raise HTTPException(422, detail={"issues": issues, "status_id": result["status_id"]})
    return dict(**META, result=result)
