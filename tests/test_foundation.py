from __future__ import annotations

from agriedge.i18n import MAIN_STEPS, direction, t
from agriedge.models import (
    AssessmentResult,
    AssessmentStatus,
    Crop,
    GrowingEnvironment,
    GrowthStage,
    Language,
    Screen,
    SharedContext,
    SoilType,
)
from agriedge.nutrients import assess_nutrients
from agriedge.questionnaires import C01_OPTIONS, C02_OPTIONS, C03_OPTIONS, C04_OPTIONS, shared_context_complete
from agriedge.watering import assess_watering


def test_shared_context_options_match_spec():
    assert [o.value for o in C01_OPTIONS] == ["tomato", "other_crop", "not_sure"]
    assert [o.value for o in C02_OPTIONS] == [
        "open_field",
        "soil_greenhouse",
        "soil_container",
        "hydroponic_soilless",
        "not_sure",
    ]
    assert [o.value for o in C03_OPTIONS] == [
        "seedling",
        "vegetative",
        "flowering",
        "fruiting_ripening",
        "not_sure",
    ]
    assert [o.value for o in C04_OPTIONS] == ["sandy", "loamy", "clay", "mixed_other", "not_sure"]


def test_shared_context_complete():
    ctx = SharedContext()
    assert shared_context_complete(ctx) is False
    ctx.crop = Crop.TOMATO
    ctx.growing_environment = GrowingEnvironment.OPEN_FIELD
    ctx.growth_stage = GrowthStage.SEEDLING
    ctx.soil_type = SoilType.LOAMY
    assert shared_context_complete(ctx) is True


def test_pure_assessment_stubs_return_contract_without_ui():
    shared = SharedContext(crop=Crop.TOMATO)
    w = assess_watering(shared, {"W01": "dry"})
    n = assess_nutrients(shared, {"N01": "yes"})
    assert isinstance(w, AssessmentResult)
    assert isinstance(n, AssessmentResult)
    assert w.status_id == AssessmentStatus.PENDING_IMPLEMENTATION.value
    assert n.status_id == AssessmentStatus.PENDING_IMPLEMENTATION.value
    assert w.rule_version == "v4.0-foundation"
    assert "watering_engine_not_implemented" in w.context_warnings
    assert "nutrient_engine_not_implemented" in n.context_warnings


def test_i18n_direction_and_step_labels():
    assert direction(Language.EN) == "ltr"
    assert direction(Language.AR) == "rtl"
    assert MAIN_STEPS == [Screen.DISEASE, Screen.WATERING, Screen.NUTRIENT]
    assert "Agri-Edge" in t("app_name", Language.EN)
    assert t("next", Language.AR) == "التالي"
