"""Structured watering cases (30 of the 60-case target; nutrients add the other 30).

Split: 20 watering + 5 overlapping / alternative-cause + 5 missing / contradictory.
``spec`` marks the examples listed in spec section 09.
"""
from __future__ import annotations

from dataclasses import dataclass, field

BASE = {
    "C01": "tomato", "C02": "open_field", "C03": "vegetative",
    "W01": "adequately_moist", "W02": "below_surface_near_roots", "W03": "normal", "W04": "no",
}


def A(**over):
    """Valid baseline plant, with overrides. A value of ... removes the key."""
    answers = dict(BASE)
    for key, value in over.items():
        if value is ...:
            answers.pop(key, None)
        else:
            answers[key] = value
    return answers


@dataclass(frozen=True)
class Case:
    id: str
    category: str                 # watering | overlap | missing_contradictory
    description: str
    answers: dict
    expected: str                 # expected status_id
    critical: bool = False
    spec: bool = False
    issue_codes: tuple = ()       # validation issue codes that must be present
    warning_ids: tuple = ()       # context warning ids that must be present
    first_step_id: str | None = None
    absent_warning_ids: tuple = ()


CASES = [
    # ---- 20 watering ---------------------------------------------------------
    Case("W-01", "watering", "dry + below surface + good drainage -> possible watering need",
         A(W01="dry"), "WR05", spec=True),
    Case("W-02", "watering", "dry surface only + hot + windy -> insufficient evidence",
         A(W01="dry", W02="surface_only", W09="35+", W12="strong"), "WR03", critical=True, spec=True),
    Case("W-03", "watering", "saturated + wilt + hot -> excess moisture, do not water",
         A(W01="very_wet_saturated", W04="mild", W05="midday_recovers", W09="35+"), "WR02", critical=True, spec=True,
         first_step_id="WR02.S1"),
    Case("W-04", "watering", "dry + standing water -> excess-moisture warning wins over conflict",
         A(W01="dry", W03="standing_water"), "WR02", critical=True, spec=True, warning_ids=("CF01.W1",)),
    Case("W-05", "watering", "adequately moist + mild midday wilt that recovers -> possible heat stress",
         A(W04="mild", W05="midday_recovers"), "WR08", spec=True),
    Case("W-06", "watering", "adequately moist + severe persistent wilt -> other stress",
         A(W04="severe", W05="persistent_all_day"), "WR07", spec=True, first_step_id="CW04.S1"),
    Case("W-07", "watering", "very wet + surface-only check still -> excess moisture (design Q1)",
         A(W01="very_wet_saturated", W02="surface_only"), "WR02", critical=True, first_step_id="WR02.S1"),
    Case("W-08", "watering", "very wet + check not sure -> excess moisture",
         A(W01="very_wet_saturated", W02="not_sure"), "WR02", critical=True, first_step_id="WR02.S1"),
    Case("W-09", "watering", "standing water + moisture unknown -> excess moisture",
         A(W01="not_sure", W02="not_sure", W03="standing_water"), "WR02", critical=True, first_step_id="WR02.S1"),
    Case("W-10", "watering", "dry + slow drainage -> conflicting evidence, no automatic irrigation",
         A(W01="dry", W03="slow"), "WR04", critical=True),
    Case("W-11", "watering", "dry + drainage unknown -> recheck before watering",
         A(W01="dry", W03="not_sure"), "WR06", critical=True),
    Case("W-12", "watering", "slightly moist -> recheck before watering",
         A(W01="slightly_moist"), "WR06"),
    Case("W-13", "watering", "adequately moist, no wilt, normal drainage -> no immediate need",
         A(), "WR09"),
    Case("W-14", "watering", "adequately moist, no wilt, slow drainage -> recheck",
         A(W03="slow"), "WR06"),
    Case("W-15", "watering", "moisture unknown -> insufficient evidence",
         A(W01="not_sure"), "WR03", critical=True),
    Case("W-16", "watering", "adequately moist but surface-only + severe wilt -> insufficient evidence, not WR07",
         A(W02="surface_only", W04="severe", W05="persistent_all_day"), "WR03", critical=True),
    Case("W-17", "watering", "adequately moist + mild wilt morning/evening -> uncertain",
         A(W04="mild", W05="morning_evening"), "WR10"),
    Case("W-18", "watering", "adequately moist + wilting not sure -> uncertain",
         A(W04="not_sure"), "WR10"),
    Case("W-19", "watering", "other crop -> scope gate", A(C01="other_crop"), "WR01", critical=True, spec=True),
    Case("W-20", "watering", "hydroponic -> scope gate (even with standing water)",
         A(C02="hydroponic_soilless", W03="standing_water"), "WR01", critical=True, spec=True),

    # ---- 5 overlapping / alternative cause -----------------------------------
    Case("O-01", "overlap", "dry + severe wilt + rapid decline -> WR05, expert assessment FIRST",
         A(W01="dry", W04="severe", W05="persistent_all_day", W15=["rapid_decline"]), "WR05", critical=True,
         first_step_id="CW04.S1", warning_ids=("CW04.W1",)),
    Case("O-02", "overlap", "saturated + severe wilt + heat/wind/low humidity -> still do not water",
         A(W01="very_wet_saturated", W04="severe", W05="persistent_all_day", W09="35+", W10="low", W12="strong",
           W11="full_direct_sun"), "WR02", critical=True, first_step_id="WR02.S1",
         warning_ids=("CW01.W1", "CW04.W1")),
    Case("O-03", "overlap", "dry despite irrigation 24 h ago + blocked dripper -> WR05 + delivery warnings",
         A(W01="dry", W06="within_24_hours", W14="blocked_dripper_uneven"), "WR05",
         warning_ids=("CW02.W1", "CW05.W1")),
    Case("O-04", "overlap", "moist + severe wilt + several plants -> WR07 with expert step first",
         A(W04="severe", W05="persistent_all_day", W15=["nearby_plants_affected"]), "WR07",
         first_step_id="CW04.S1"),
    Case("O-05", "overlap", "cool + humid + shaded but moisture unknown -> WR03, weather does not prove moisture",
         A(W01="not_sure", W02="not_sure", W09="<15", W10="high", W11="mostly_shade"), "WR03",
         warning_ids=("CW06.W1",), absent_warning_ids=("CW01.W1",)),

    # ---- 5 missing / contradictory -------------------------------------------
    Case("M-01", "missing_contradictory", "W15 'none' + 'rapid decline' -> contradiction flagged, sign kept",
         A(W01="dry", W15=["none_observed", "rapid_decline"]), "WR05", critical=True,
         issue_codes=("CONTRADICTION",), first_step_id="CW04.S1"),
    Case("M-02", "missing_contradictory", "garbage value 'banana' in W01 -> reported as invalid, treated as not sure",
         A(W01="banana"), "WR03", critical=True, issue_codes=("INVALID_VALUE",)),
    Case("M-03", "missing_contradictory", "W04 'no' with stale W05 'persistent all day' -> W05 ignored",
         A(W04="no", W05="persistent_all_day"), "WR09", critical=True, issue_codes=("HIDDEN_ANSWER_IGNORED",)),
    Case("M-04", "missing_contradictory", "nothing answered -> crop not confirmed, scope gate, issues listed",
         {}, "WR01", critical=True, issue_codes=("MISSING",)),
    Case("M-05", "missing_contradictory", "moisture 'not checked' but 'checked below surface' -> contradiction",
         A(W01="not_sure", W02="below_surface_near_roots"), "WR03", critical=True, issue_codes=("CONTRADICTION",)),
]
assert len(CASES) == 30 and len({c.id for c in CASES}) == 30
