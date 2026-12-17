from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.nutrients_api import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)
path = "/assessments/nutrients"
base = dict(C01="tomato", C02="open_field", N01="yes", N02="older_lower",
            N03=["yellow"], N04=["between_veins"], N05="greener", N06="normal",
            N09="normal", N11=["none"], N14="adequately_moist", N15="normal")


def test_questions():
    questions = client.get(path + "/questions").json()["questions"]
    assert len(questions) == 23
    assert [q["code"] for q in questions if q["multiple"]] == ["N03", "N04", "N11", "N17"]


def test_v4_cases():
    cases = [
        ("NR06", {}), ("NR04", dict(N04=["whole_leaf"], N05="also_pale_yellow", N09="slow_stunted")),
        ("NR05", dict(N04=["edges_tips"], N06="brown_dry_scorched")),
        ("NR07", dict(N02="younger_upper")), ("NR08", dict(N02="both")),
        ("NR08", dict(N06="yellow")), ("NR09", dict(N01="no")),
        ("NR02", dict(N14="very_wet_saturated")), ("NR02", dict(N14="dry")),
        ("NR02", dict(N15="standing_water")), ("NR03", dict(N11=["fuzzy_growth"])),
        ("NR03", dict(N13="rapidly_worsening")), ("NR03", dict(N17=["white_crust"])),
        ("NR03", dict(N10="damaged_discolored")), ("NR01", dict(C01="other_crop")),
        ("NR01", dict(C02="hydroponic_soilless")), ("NR01", dict(N02="not_sure")),
        ("NR01", dict(N14="not_sure")), ("NR01", dict(N04=["none","whole_leaf"])),
        ("NR01", dict(N11=["none","dark_spots"])), ("NR01", dict(N09="arbitrary text")),
    ]
    for expected, changes in cases:
        response = client.post(path, json={"answers": dict(base, **changes)})
        assert response.status_code == 200
        body = response.json()
        assert body["requires_expert_review"]
        result = body["result"]
        assert result["status_id"] == expected, (changes, result)
        assert result["source_ids"] and result["title_ar"]


def test_validation():
    assert client.post(path, json={"answers": {}, "strict": True}).status_code == 422
    response = client.post(path, json={"answers": dict(base, N11=["not_sure"])})
    assert response.json()["result"]["context_warnings"] == ["N11_unassessed", "N17_unassessed"]
