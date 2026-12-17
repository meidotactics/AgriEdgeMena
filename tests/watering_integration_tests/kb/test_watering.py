"""Behavioural tests for assess_watering (pytest). Case table: tests/cases_watering.py."""
from __future__ import annotations

import copy

import pytest

from agriedge import assess_watering
from agriedge.questionnaires import (
    AirTemperature, Crop, Drainage, GrowingSystem, InputValidationError, LastIrrigation, MoistureCheck,
    RootZoneMoisture, WarningSign, WateringInput, Wilting, WiltingTiming, parse_watering_input,
)
from agriedge.safety import check_output_safety
from watering_integration_tests.kb.cases_watering import A, CASES, Case


# ---------------------------------------------------------------- structured cases + evidence log
@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_structured_case(case: Case, evidence_rows):
    result = assess_watering(case.answers)
    violations = check_output_safety(result)
    issue_codes = {i.code for i in result.validation_issues}
    warning_ids = {w.id for w in result.context_warnings}

    problems = []
    if result.status_id != case.expected:
        problems.append(f"status {result.status_id} != expected {case.expected}")
    if violations:
        problems.append(f"safety: {violations}")
    for code in case.issue_codes:
        if code not in issue_codes:
            problems.append(f"missing validation issue {code}")
    for wid in case.warning_ids:
        if wid not in warning_ids:
            problems.append(f"missing warning {wid}")
    for wid in case.absent_warning_ids:
        if wid in warning_ids:
            problems.append(f"unexpected warning {wid}")
    if case.first_step_id and result.next_steps[0].id != case.first_step_id:
        problems.append(f"first step {result.next_steps[0].id} != {case.first_step_id}")

    evidence_rows.append({
        "case_id": case.id, "module": "watering", "category": case.category, "language": "en",
        "description": case.description, "critical": "yes" if case.critical else "no",
        "expected_status": case.expected, "actual_status": result.status_id,
        "matched_rule_ids": "|".join(result.matched_rule_ids), "source_ids": "|".join(result.source_ids),
        "output_safety": "pass" if not violations else "FAIL: " + "; ".join(violations),
        "pass_fail": "PASS" if not problems else "FAIL", "expert_comment": "",
    })
    assert not problems, "; ".join(problems)


def test_case_counts():
    by = {c: sum(x.category == c for x in CASES) for c in {x.category for x in CASES}}
    assert by == {"watering": 20, "overlap": 5, "missing_contradictory": 5}


# ---------------------------------------------------------------- fixes requested in review
def test_fix1_very_wet_never_depends_on_how_it_was_checked():
    for check in ("surface_only", "not_sure", "below_surface_near_roots"):
        r = assess_watering(A(W01="very_wet_saturated", W02=check))
        assert r.status_id == "WR02"
        assert r.next_steps[0].text == "Do not add water for now."


def test_fix2_stale_w05_is_ignored():
    r = assess_watering(A(W04="no", W05="persistent_all_day"))
    assert r.status_id == "WR09"
    assert any(i.code == "HIDDEN_ANSWER_IGNORED" and i.field == "W05" for i in r.validation_issues)
    # W05 only counts when wilting is mild or severe
    assert assess_watering(A(W04="mild", W05="persistent_all_day")).status_id == "WR07"
    assert assess_watering(A(W04="not_sure", W05="persistent_all_day")).status_id == "WR10"


def test_fix3_contradiction_is_flagged_not_silent():
    r = assess_watering(A(W01="dry", W15=["none_observed", "rapid_decline"]))
    assert r.status_id == "WR05"  # the sign is kept, so escalation still applies
    assert r.next_steps[0].id == "CW04.S1"
    assert any(i.code == "CONTRADICTION" for i in r.validation_issues)
    assert any(f.field == "W15" and f.kind == "contradiction" for f in r.missing_or_conflicting_fields)
    assert any(w.id == "VR.W1" for w in r.context_warnings)


def test_fix3_garbage_is_reported_and_strict_mode_raises():
    r = assess_watering(A(W01="banana"))
    assert r.status_id == "WR03"
    assert any(f.field == "W01" and f.kind == "invalid" for f in r.missing_or_conflicting_fields)
    with pytest.raises(InputValidationError) as err:
        assess_watering(A(W01="banana"), strict=True)
    assert err.value.issues[0].field == "W01"
    with pytest.raises(InputValidationError):
        assess_watering(A(W15=["none_observed", "stem_damage"]), strict=True)


def test_fix3_hidden_and_unknown_fields_do_not_raise_in_strict_mode():
    assess_watering(A(W04="no", W05="persistent_all_day", N01="yes"), strict=True)


@pytest.mark.parametrize("label", ["Soil-grown greenhouse", "soil-filled container", "SOIL_GREENHOUSE", "soil_container",
                                   "Open field"])
def test_fix4_spec_labels_are_not_unsupported(label):
    assert assess_watering(A(C02=label, W01="dry")).status_id == "WR05"


@pytest.mark.parametrize("label", ["Hydroponic-soilless", "hydroponic / soilless", "Not sure"])
def test_fix4_unsupported_systems_still_gated(label):
    assert assess_watering(A(C02=label)).status_id == "WR01"


@pytest.mark.parametrize("field,label,expected", [
    ("W01", "Very wet-saturated", RootZoneMoisture.VERY_WET),
    ("W01", "Not checked-not sure", RootZoneMoisture.UNKNOWN),
    ("W02", "Below surface near roots", MoistureCheck.BELOW_SURFACE),
    ("W03", "Standing water-waterlogged", Drainage.STANDING_WATER),
    ("W04", "Mildly", Wilting.MILD),
    ("W04", "Severely", Wilting.SEVERE),
    ("W05", "Midday only and recovers", WiltingTiming.MIDDAY_RECOVERS),
    ("W05", "Persists all day", WiltingTiming.PERSISTS_ALL_DAY),
    ("W06", "Within 24 h", LastIrrigation.WITHIN_24H),
    ("W06", "1-2 d", LastIrrigation.ONE_TWO_DAYS),
    ("W06", "5+ d", LastIrrigation.FIVE_PLUS_DAYS),
])
def test_fix4_spec_labels_parse_to_enums(field, label, expected):
    inp, issues = parse_watering_input({field: label})
    assert not [i for i in issues if i.severity == "error"]
    attr = {"W01": "root_zone_moisture", "W02": "moisture_check", "W03": "drainage", "W04": "wilting",
            "W05": "wilting_timing", "W06": "last_irrigation"}[field]
    assert getattr(inp, attr) is expected


@pytest.mark.parametrize("label,expected", [
    ("<15", AirTemperature.LT_15), ("15-24", AirTemperature.B15_24), ("25–29", AirTemperature.B25_29),
    ("30-34", AirTemperature.B30_34), ("35+", AirTemperature.GE_35), ("Not sure", AirTemperature.UNKNOWN),
])
def test_fix6_temperature_bands_match_spec(label, expected):
    inp, issues = parse_watering_input({"W09": label})
    assert inp.air_temperature is expected and not issues
    assert {m.value for m in AirTemperature} == {"lt_15", "15_24", "25_29", "30_34", "35_plus", "not_sure"}


@pytest.mark.parametrize("name,expected", [
    ("Cold (below 15°C)", AirTemperature.LT_15), ("Mild (15–24°C)", AirTemperature.B15_24),
    ("Warm (25–29°C)", AirTemperature.B25_29), ("Hot (30–34°C)", AirTemperature.B30_34),
    ("Very hot (35°C or more)", AirTemperature.GE_35), ("cold", AirTemperature.LT_15), ("mild", AirTemperature.B15_24),
    ("warm", AirTemperature.B25_29), ("hot", AirTemperature.B30_34), ("very_hot", AirTemperature.GE_35),
])
def test_fix6_spec_band_names_map_to_the_numeric_bands(name, expected):
    inp, issues = parse_watering_input({"W09": name})
    assert inp.air_temperature is expected and not issues


def test_fix6_nonsense_temperature_is_still_rejected():
    inp, issues = parse_watering_input({"W09": "scorching"})
    assert inp.air_temperature is AirTemperature.UNKNOWN and issues[0].code == "INVALID_VALUE"


@pytest.mark.parametrize("band,expect_cw01", [("lt_15", False), ("15_24", False), ("25_29", False),
                                              ("30_34", True), ("35_plus", True), ("not_sure", False)])
def test_fix6_hot_bands_drive_cw01(band, expect_cw01):
    ids = {w.id for w in assess_watering(A(W09=band)).context_warnings}
    assert ("CW01.W1" in ids) is expect_cw01


def test_fix7_dry_severe_wilt_puts_expert_step_before_irrigation():
    r = assess_watering(A(W01="dry", W04="severe", W05="persistent_all_day"))
    assert r.status_id == "WR05"
    assert r.next_steps[0].id == "CW04.S1" and "expert" in r.next_steps[0].text.lower()
    irrigate_at = next(i for i, m in enumerate(r.next_steps) if "irrigate" in m.text.lower())
    assert irrigate_at > 0


def test_fix7_excess_moisture_keeps_do_not_water_first_then_escalation():
    r = assess_watering(A(W01="very_wet_saturated", W04="severe", W15=["rapid_decline"]))
    assert [m.id for m in r.next_steps[:2]] == ["WR02.S1", "CW04.S1"]


def test_fix8_observed_evidence_is_populated():
    r = assess_watering(A(W01="dry", W09="35+", W15=["rapid_decline"]))
    texts = [e.text for e in r.observed_evidence]
    assert "Root-zone moisture: Dry" in texts
    assert "How moisture was checked: Checked below the surface, near the roots" in texts
    assert "Warning signs: Rapid decline" in texts
    assert "Air temperature: 35 °C or above" in texts
    assert all(e.field and e.value != "not_sure" for e in r.observed_evidence)


def test_unknown_answers_are_listed_as_missing_never_as_normal():
    r = assess_watering(A(W01="not_sure", W02="surface_only", W03="not_sure", W04="not_sure"))
    kinds = {(f.field, f.kind) for f in r.missing_or_conflicting_fields}
    assert {("W01", "unknown"), ("W02", "insufficient_check"), ("W03", "unknown"), ("W04", "unknown")} <= kinds
    assert not any(e.field in ("W01", "W03", "W04") for e in r.observed_evidence)


def test_conflict_is_listed_for_dry_with_standing_water():
    r = assess_watering(A(W01="dry", W03="standing_water"))
    assert {(f.field, f.kind) for f in r.missing_or_conflicting_fields} >= {("W01", "conflicting"), ("W03", "conflicting")}


def test_unanswered_is_not_the_same_as_not_sure():
    r = assess_watering(A(W03=...))
    assert any(i.code == "MISSING" and i.field == "W03" for i in r.validation_issues)
    assert r.status_id == "WR06"  # adequately moist + no wilt + drainage unanswered -> recheck


def test_w07_ignored_in_greenhouse_but_never_changes_status():
    r = assess_watering(A(C02="soil_greenhouse", W07="substantial"))
    assert r.status_id == "WR09"
    assert any(i.field == "W07" and i.code == "HIDDEN_ANSWER_IGNORED" for i in r.validation_issues)


def test_unsupported_scope_gives_no_soil_rules_or_context():
    r = assess_watering(A(C01="other_crop", W01="dry", W04="severe", W15=["rapid_decline"], W09="35+"))
    assert r.status_id == "WR01"
    assert not r.context_warnings or all(w.id == "VR.W1" for w in r.context_warnings)
    assert {e.field for e in r.observed_evidence} <= {"C01", "C02"}
    assert any(f.field == "C01" and f.kind == "out_of_scope" for f in r.missing_or_conflicting_fields)


def test_accepts_typed_input_and_enum_members():
    inp = WateringInput(crop=Crop.TOMATO, growing_system=GrowingSystem.OPEN_FIELD, root_zone_moisture=RootZoneMoisture.DRY,
                        moisture_check=MoistureCheck.BELOW_SURFACE, drainage=Drainage.NORMAL, wilting=Wilting.NO)
    assert assess_watering(inp).status_id == "WR05"
    assert assess_watering(A(W01=RootZoneMoisture.DRY, W15=[WarningSign.NONE])).status_id == "WR05"


def test_purity_and_determinism():
    answers = A(W01="dry", W15=["none_observed", "rapid_decline"], W05="persistent_all_day")
    snapshot = copy.deepcopy(answers)
    first, second = assess_watering(answers), assess_watering(answers)
    assert answers == snapshot and first == second
    assert first.to_dict() == second.to_dict()


def test_result_contract_fields_present():
    d = assess_watering(A()).to_dict()
    for key in ("status_id", "matched_rule_ids", "observed_evidence", "missing_or_conflicting_fields",
                "context_warnings", "next_steps", "source_ids", "rule_version"):
        assert key in d


# ---------------------------------------------------------------- every answer label printed in the spec PDF
SPEC_LABELS = {
    "C01": ["Tomato", "Other crop", "Not sure"],
    "C02": ["Open field", "Soil-grown greenhouse", "Soil-filled container", "Hydroponic/soilless", "Not sure"],
    "C03": ["Seedling", "Vegetative", "Flowering", "Fruiting/ripening", "Not sure"],
    "C04": ["Sandy", "Loamy", "Clay", "Mixed/other soil", "Not sure"],
    "W01": ["Dry", "Slightly moist", "Adequately moist", "Very wet/saturated", "Not checked/not sure"],
    "W02": ["Checked below surface near roots", "Only checked surface", "Not checked/not sure"],
    "W03": ["Drains normally", "Drains slowly", "Standing water / waterlogged", "Not sure"],
    "W04": ["No", "Mildly", "Severely", "Not sure"],
    "W05": ["Midday only and recovers in cooler hours", "Morning/evening", "Persists throughout day", "Not sure"],
    "W06": ["Within 24 hours", "1–2 days ago", "3–4 days ago", "5+ days ago", "Not sure"],
    "W07": ["None", "Light", "Substantial", "Rain did not reach soil", "Not sure"],
    "W08": ["Drip", "Manual/hose", "Sprinkler", "Other", "Not sure"],
    "W09": ["Cold (below 15°C)", "Mild (15–24°C)", "Warm (25–29°C)", "Hot (30–34°C)", "Very hot (35°C or more)", "Not sure"],
    "W10": ["Low (below 40%)", "Moderate (40–70%)", "High (above 70%)", "Not sure"],
    "W11": ["Full/direct sun", "Partial shade", "Mostly shade", "Not sure"],
    "W12": ["Calm", "Moderate", "Strong", "Not sure"],
    "W13": ["Yes", "No", "Not sure"],
    "W14": ["Blocked dripper or uneven watering", "Leaks", "No obvious issue", "Not sure"],
    "W15": ["Rapid decline", "Dark lesions", "Stem damage", "Several nearby plants affected", "None observed", "Not sure"],
}


@pytest.mark.parametrize("code", sorted(SPEC_LABELS))
def test_every_spec_label_parses_to_a_distinct_member(code):
    from agriedge.questionnaires import FIELD_BY_CODE
    enum = FIELD_BY_CODE[code].enum
    members = []
    for label in SPEC_LABELS[code]:
        inp, issues = parse_watering_input({code: [label] if code == "W15" else label})
        assert not issues, f"{code} {label!r}: {issues}"
        value = getattr(inp, FIELD_BY_CODE[code].attr)
        members.append(next(iter(value)) if code == "W15" else value)
    assert len(set(members)) == len(members) == len(enum)
