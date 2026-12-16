from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.plant_health_api import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)
path = "/assessments/plant-health"
answers = dict(temperature_c=22.9, humidity_percent=57.91,
               soil_moisture_percent=52.23, soil_ph=6.58,
               nutrient_level=58.43, light_intensity_lux=23270.55)


def test_saved_svm():
    response = client.post(path, json={"answers": answers})
    assert response.status_code == 200
    body = response.json()
    assert body["label"] == "Healthy" and body["health_status"] == 1
    assert round(body["decision_score"], 3) == -0.411
    assert body["nutrient_deficiency_cause"] is None


def test_invalid_answers():
    for invalid in [{}, dict(answers, soil_moisture_percent=101),
                    dict(answers, soil_ph=True), dict(answers, health_score=80)]:
        assert client.post(path, json={"answers": invalid}).status_code == 422
