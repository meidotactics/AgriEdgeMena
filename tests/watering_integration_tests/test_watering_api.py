from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.watering_api import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)


def test_watering_questions_schema_returns_19_fields():
    response = client.get("/assessments/watering/questions")
    assert response.status_code == 200
    body = response.json()
    assert body["module"] == "watering"
    assert body["rule_version"] == "2.0.0"
    assert body["requires_expert_review"] is True
    assert body["review_status"] == "draft_pending_expert_review"
    assert len(body["questions"]) == 19
    assert body["questions"][0]["code"] == "C01"
    assert body["questions"][-1]["code"] == "W15"
    assert body["questions"][-1]["multiple"] is True


def test_watering_assessment_dry_root_zone_returns_wr05():
    response = client.post(
        "/assessments/watering",
        json={
            "answers": {
                "C01": "tomato",
                "C02": "open_field",
                "W01": "dry",
                "W02": "below_surface_near_roots",
                "W03": "normal",
                "W04": "no",
            }
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["result"]["status_id"] == "WR05"
    assert body["result"]["rule_version"] == "2.0.0"
    assert body["result"]["next_steps"][0]["id"] == "WR05.S1"
    assert body["requires_expert_review"] is True


def test_watering_assessment_keeps_excess_moisture_safety_rule():
    response = client.post(
        "/assessments/watering",
        json={
            "answers": {
                "C01": "tomato",
                "C02": "open_field",
                "W01": "very_wet_saturated",
                "W02": "surface_only",
                "W03": "normal",
                "W04": "mild",
            }
        },
    )
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["status_id"] == "WR02"
    assert result["next_steps"][0]["text"] == "Do not add water for now."


def test_strict_mode_rejects_invalid_answers_with_422():
    response = client.post(
        "/assessments/watering",
        json={"strict": True, "answers": {"W01": "banana"}},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["issues"][0]["code"] == "INVALID_VALUE"


def test_missing_answers_are_reported_instead_of_fabricated():
    response = client.post("/assessments/watering", json={"answers": {}})
    assert response.status_code == 200
    result = response.json()["result"]
    assert result["status_id"] == "WR01"
    assert result["missing_or_conflicting_fields"]
    assert any(issue["code"] == "MISSING" for issue in result["validation_issues"])
def test_missing_field_is_not_duplicated_as_unknown():
    response = client.post(
        "/assessments/watering",
        json={
            "answers": {
                "C01": "tomato",
                "C02": "open_field",
                "W01": "dry",
                "W02": "below_surface_near_roots",
                # W03 متروك عمداً بدون إجابة
                "W04": "no",
            }
        },
    )

    assert response.status_code == 200
    result = response.json()["result"]

    entries = [
        item
        for item in result["missing_or_conflicting_fields"]
        if item["field"] == "W03"
    ]

    assert len(entries) == 1
    assert entries[0]["kind"] == "missing"