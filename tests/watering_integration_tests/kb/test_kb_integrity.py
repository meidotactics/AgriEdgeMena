"""Knowledge-base integrity and behavioural sweep (replaces the regex-on-source validate_kb.py)."""
from __future__ import annotations

import itertools
import json

import pytest

from agriedge import assess_watering
from agriedge.knowledge import KB_DIR, load_knowledge, validate_module
from agriedge.questionnaires import WATERING_FIELDS, Choice, _lookup
from agriedge.rule_engine import evaluate, validate_condition
from agriedge.safety import check_output_safety

KB = load_knowledge()
WATERING = KB.modules["watering"]
ALLOWED = {f.code: {m.value for m in f.enum} for f in WATERING_FIELDS}


def test_json_files_are_valid_and_kb_validates():
    for name in ("rules.json", "references.json"):
        json.loads((KB_DIR / name).read_text(encoding="utf-8"))
    assert validate_module(WATERING, ALLOWED, KB.references) == []


def test_every_enum_has_explicit_unknown_and_no_alias_collisions():
    for spec in WATERING_FIELDS:
        assert spec.enum.UNKNOWN.value == "not_sure"
        _lookup(spec.enum)  # raises on collision


def test_conditions_are_executable_not_prose():
    for rule in WATERING.primary_rules:
        assert isinstance(rule.condition, dict)
        assert validate_condition(rule.condition, ALLOWED) == []
    assert validate_condition({"field": "W01", "eq": "soggy"}, ALLOWED)            # illegal value
    assert validate_condition({"field": "W99", "eq": "dry"}, ALLOWED)               # unknown field
    assert validate_condition("The root zone is dry", ALLOWED)                      # prose
    assert validate_condition({"all": []}, ALLOWED)                                 # empty


def test_rule_text_comes_from_json_not_python():
    """Changing the JSON text must change what the engine returns (JSON is the source of truth)."""
    r = assess_watering({"C01": "tomato", "C02": "open_field", "W01": "very_wet_saturated",
                         "W02": "surface_only", "W03": "normal", "W04": "no"})
    rule = next(x for x in WATERING.primary_rules if x.id == "WR02")
    assert [m.text for m in r.next_steps] == [m.text for m in rule.steps]
    assert list(r.source_ids) == list(rule.source_ids)
    assert r.reason == rule.reason and r.caution == rule.caution


def test_every_rule_has_a_verified_source_including_wr01_and_wr10():
    for rule in WATERING.primary_rules:
        assert rule.source_ids, rule.id
        assert all(KB.references[s]["verified"] for s in rule.source_ids)
    assert {"WR01", "WR10"} <= {r.id for r in WATERING.primary_rules if r.source_ids}


def test_references_file_lists_all_nine_spec_sources():
    ids = set(KB.references)
    assert {str(i) for i in range(1, 10)} <= ids
    for i in range(1, 10):
        ref = KB.references[str(i)]
        assert ref["title"] and ref["organization"] and ref["url"].startswith("https://") and ref["verified"]


def test_every_status_has_steps_reason_caution_and_review_status():
    for r in WATERING.primary_rules:
        assert r.steps and r.reason and r.caution and r.version and r.review_status


# ------------------------------------------------------------------ exhaustive behavioural sweep
_C01 = ["tomato", "other_crop", "not_sure"]
_C02 = ["open_field", "soil_greenhouse", "soil_container", "hydroponic_soilless", "not_sure"]
_W01 = ["dry", "slightly_moist", "adequately_moist", "very_wet_saturated", "not_sure"]
_W02 = ["below_surface_near_roots", "surface_only", "not_sure"]
_W03 = ["normal", "slow", "standing_water", "not_sure"]
_W04 = ["no", "mild", "severe", "not_sure"]
_W05 = ["midday_recovers", "morning_evening", "persistent_all_day", "not_sure"]
_W15 = [None, ["none_observed"], ["rapid_decline"]]
SOIL = {"open_field", "soil_greenhouse", "soil_container"}


def _all_inputs():
    for c01, c02, w01, w02, w03, w04, w05, w15 in itertools.product(_C01, _C02, _W01, _W02, _W03, _W04, _W05, _W15):
        a = {"C01": c01, "C02": c02, "W01": w01, "W02": w02, "W03": w03, "W04": w04, "W05": w05}
        if w15 is not None:
            a["W15"] = w15
        yield a


def test_sweep_safety_invariants_hold_for_every_combination():
    count = 0
    for a in _all_inputs():
        r = assess_watering(a)
        count += 1
        in_scope = a["C01"] == "tomato" and a["C02"] in SOIL
        ctx = f"{a} -> {r.status_id}"
        # scope gate
        assert (r.status_id == "WR01") == (not in_scope), ctx
        if not in_scope:
            assert not [w for w in r.context_warnings if w.id != "VR.W1"], ctx
            continue
        # excess water always wins, however it was checked
        if a["W01"] == "very_wet_saturated" or a["W03"] == "standing_water":
            assert r.status_id == "WR02", ctx
            assert r.next_steps[0].text == "Do not add water for now.", ctx
        # only verified dry + below surface + normal drainage may say "possible watering need"
        if r.status_id == "WR05":
            assert (a["W01"], a["W02"], a["W03"]) == ("dry", "below_surface_near_roots", "normal"), ctx
        # moisture-based "adequate" rules never rest on surface/unknown evidence
        if r.status_id in ("WR07", "WR08", "WR09"):
            assert a["W01"] == "adequately_moist" and a["W02"] == "below_surface_near_roots", ctx
        if r.status_id == "WR07":  # stale W05 can never create WR07
            assert a["W04"] == "severe" or (a["W04"] == "mild" and a["W05"] == "persistent_all_day"), ctx
        if r.status_id in ("WR08", "WR09"):
            assert a["W04"] in ("mild", "no"), ctx
        # escalation placement
        escalate = a["W04"] == "severe" or "rapid_decline" in a.get("W15", [])
        ids = [m.id for m in r.next_steps]
        if escalate:
            assert ("CW04.S1" in ids), ctx
            assert ids.index("CW04.S1") == (1 if r.status_id == "WR02" else 0), ctx
        else:
            assert "CW04.S1" not in ids, ctx
        # contract and traceability
        assert r.matched_rule_ids == (r.status_id,) and r.next_steps and r.source_ids, ctx
        assert not check_output_safety(r), ctx
    assert count == 3 * 5 * 5 * 3 * 4 * 4 * 4 * 3


def test_sweep_never_returns_a_watering_instruction_for_unknown_core_evidence():
    for a in _all_inputs():
        r = assess_watering(a)
        if r.status_id != "WR05":
            for text in r.texts():
                assert "irrigate the root zone" not in text.lower()
