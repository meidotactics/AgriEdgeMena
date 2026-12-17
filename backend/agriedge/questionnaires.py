"""Typed questionnaire model for the Agri-Edge tomato watering assessment.

* Every question is an Enum with an explicit ``UNKNOWN`` member ("Not sure").
* No answer is preselected: an unanswered question is ``None``, which is
  different from ``UNKNOWN`` (the farmer chose "Not sure").
* Parsing accepts the stable developer code (``"soil_greenhouse"``), the enum
  member itself, or the spec's own label (``"Soil-grown greenhouse"``).
  Anything else is reported as an ``INVALID_VALUE`` issue and treated as UNKNOWN.
* Field codes (C01..W15) are the stable keys shared with the UI and the JSON KB.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Iterable, Mapping

_UNKNOWN_ALIASES = ("unknown", "not_checked", "not_checked_not_sure", "not_sure_not_checked")


def _norm(text: Any) -> str:
    s = str(text).strip().lower()
    s = s.replace("<", " lt ").replace(">", " gt ").replace("+", " plus ")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


class Choice(str, Enum):
    """Enum member = (stable code, English label, *accepted aliases)."""

    label: str
    aliases: tuple

    def __new__(cls, value: str, label: str, *aliases: str):
        obj = str.__new__(cls, value)
        obj._value_ = value
        obj.label = label
        obj.aliases = aliases
        return obj

    def __str__(self) -> str:  # keeps JSON / f-strings on the stable code
        return self.value


UNKNOWN_CODE = "not_sure"


class Crop(Choice):
    TOMATO = ("tomato", "Tomato")
    OTHER = ("other_crop", "Other crop", "other")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class GrowingSystem(Choice):
    OPEN_FIELD = ("open_field", "Open field")
    SOIL_GREENHOUSE = ("soil_greenhouse", "Soil-grown greenhouse")
    SOIL_CONTAINER = ("soil_container", "Soil-filled container")
    HYDROPONIC = ("hydroponic_soilless", "Hydroponic / soilless", "hydroponic", "soilless")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class GrowthStage(Choice):
    SEEDLING = ("seedling", "Seedling")
    VEGETATIVE = ("vegetative", "Vegetative")
    FLOWERING = ("flowering", "Flowering")
    FRUITING_RIPENING = ("fruiting_ripening", "Fruiting / ripening", "fruiting", "ripening")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class SoilType(Choice):
    SANDY = ("sandy", "Sandy")
    LOAMY = ("loamy", "Loamy")
    CLAY = ("clay", "Clay")
    MIXED_OTHER = ("mixed_other", "Mixed / other", "mixed", "other", "Mixed/other soil")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class RootZoneMoisture(Choice):
    DRY = ("dry", "Dry")
    SLIGHTLY_MOIST = ("slightly_moist", "Slightly moist")
    ADEQUATELY_MOIST = ("adequately_moist", "Adequately moist")
    VERY_WET = ("very_wet_saturated", "Very wet / saturated", "very_wet", "saturated")
    UNKNOWN = (UNKNOWN_CODE, "Not checked / not sure", *_UNKNOWN_ALIASES)


class MoistureCheck(Choice):
    BELOW_SURFACE = ("below_surface_near_roots", "Checked below the surface, near the roots", "below_surface", "Checked below surface near roots")
    SURFACE_ONLY = ("surface_only", "Only the surface was checked", "only_surface", "Only checked surface")
    UNKNOWN = (UNKNOWN_CODE, "Not checked / not sure", *_UNKNOWN_ALIASES)


class Drainage(Choice):
    NORMAL = ("normal", "Drains normally", "drains_normally")
    SLOW = ("slow", "Drains slowly", "drains_slowly")
    STANDING_WATER = ("standing_water", "Standing water / waterlogged", "waterlogged", "standing_water_waterlogged")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class Wilting(Choice):
    NO = ("no", "No wilting")
    MILD = ("mild", "Mild wilting", "mildly")
    SEVERE = ("severe", "Severe wilting", "severely")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class WiltingTiming(Choice):
    MIDDAY_RECOVERS = ("midday_recovers", "Midday only, recovers", "midday_only_and_recovers", "Midday only and recovers in cooler hours")
    MORNING_EVENING = ("morning_evening", "Morning and evening")
    PERSISTS_ALL_DAY = ("persistent_all_day", "Persists all day", "persists_all_day", "persists_throughout_the_day", "Persists throughout day")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class LastIrrigation(Choice):
    WITHIN_24H = ("within_24_hours", "Within 24 hours", "within_24_h", "within_24h")
    ONE_TWO_DAYS = ("one_to_two_days", "1-2 days ago", "1_2_d", "1_2_days", "1–2 days ago")
    THREE_FOUR_DAYS = ("three_to_four_days", "3-4 days ago", "3_4_d", "3_4_days", "3–4 days ago")
    FIVE_PLUS_DAYS = ("five_or_more_days", "5 or more days ago", "5_plus_d", "5_plus_days", "5_days", "5+ days ago")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class RainReachedSoil(Choice):
    NONE = ("none", "None")
    LIGHT = ("light", "Light")
    SUBSTANTIAL = ("substantial", "Substantial")
    DID_NOT_REACH_SOIL = ("did_not_reach_soil", "Rain did not reach the soil", "Rain did not reach soil")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class IrrigationMethod(Choice):
    DRIP = ("drip", "Drip")
    MANUAL_HOSE = ("manual_hose", "Manual / hose", "manual", "hose")
    SPRINKLER = ("sprinkler", "Sprinkler")
    OTHER = ("other", "Other")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class AirTemperature(Choice):
    """Spec W09 bands (degrees C): cold <15, mild 15-24, warm 25-29, hot 30-34, very hot 35+.
    Stable codes are the numeric bands; the spec names and labels are accepted as aliases. Context only."""
    LT_15 = ("lt_15", "Below 15 °C", "<15", "cold", "Cold (below 15°C)")
    B15_24 = ("15_24", "15-24 °C", "mild", "Mild (15–24°C)")
    B25_29 = ("25_29", "25-29 °C", "warm", "Warm (25–29°C)")
    B30_34 = ("30_34", "30-34 °C", "hot", "Hot (30–34°C)")
    GE_35 = ("35_plus", "35 °C or above", "35+", "very_hot", "Very hot (35°C or more)")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class Humidity(Choice):
    LOW = ("low", "Low (below 40%)", "low_lt_40")
    MODERATE = ("moderate", "Moderate (40-70%)", "moderate_40_70")
    HIGH = ("high", "High (above 70%)", "high_gt_70")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class Sunlight(Choice):
    FULL = ("full_direct_sun", "Full sun", "full", "full_sun")
    PARTIAL_SHADE = ("partial_shade", "Partial shade")
    MOSTLY_SHADE = ("mostly_shade", "Mostly shade")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class Wind(Choice):
    CALM = ("calm", "Calm")
    MODERATE = ("moderate", "Moderate")
    STRONG = ("strong", "Strong")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class Mulch(Choice):
    YES = ("yes", "Yes")
    NO = ("no", "No")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class IrrigationProblem(Choice):
    BLOCKED_OR_UNEVEN = ("blocked_or_uneven", "Blocked dripper / uneven watering", "blocked_dripper_uneven", "blocked", "Blocked dripper or uneven watering")
    LEAKS = ("leaks", "Leaks")
    NONE_OBVIOUS = ("no_obvious_issue", "None obvious", "none_obvious", "none")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


class WarningSign(Choice):
    RAPID_DECLINE = ("rapid_decline", "Rapid decline")
    DARK_LESIONS = ("dark_lesions", "Dark lesions")
    STEM_DAMAGE = ("stem_damage", "Stem damage")
    NEARBY_PLANTS = ("nearby_plants_affected", "Several nearby plants affected", "several_nearby_plants", "Several nearby plants affected")
    NONE = ("none_observed", "None of these", "none")
    UNKNOWN = (UNKNOWN_CODE, "Not sure", *_UNKNOWN_ALIASES)


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------
_LOOKUPS: dict = {}


def _lookup(cls: type) -> dict:
    table = _LOOKUPS.get(cls)
    if table is None:
        table = {}
        for m in cls:
            keys = {_norm(m.value), _norm(m.name), _norm(m.label), *(_norm(a) for a in m.aliases)}
            for key in keys:
                if key in table and table[key] is not m:
                    raise RuntimeError(f"alias collision in {cls.__name__}: '{key}'")
                table[key] = m
        _LOOKUPS[cls] = table
    return table


def parse_choice(cls: type, raw: Any) -> Choice:
    """Return the enum member for ``raw`` or raise ValueError."""
    if isinstance(raw, cls):
        return raw
    if isinstance(raw, str):
        member = _lookup(cls).get(_norm(raw))
        if member is not None:
            return member
    raise ValueError(f"{raw!r} is not a valid {cls.__name__} answer")


# ---------------------------------------------------------------------------
# Field registry (stable codes shared with rules.json and the UI)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FieldSpec:
    code: str
    attr: str
    enum: type
    title: str
    multi: bool = False
    required: bool = False


WATERING_FIELDS: tuple = (
    FieldSpec("C01", "crop", Crop, "Crop", required=True),
    FieldSpec("C02", "growing_system", GrowingSystem, "Growing system", required=True),
    FieldSpec("C03", "growth_stage", GrowthStage, "Growth stage"),
    FieldSpec("C04", "soil_type", SoilType, "Soil type"),
    FieldSpec("W01", "root_zone_moisture", RootZoneMoisture, "Root-zone moisture", required=True),
    FieldSpec("W02", "moisture_check", MoistureCheck, "How moisture was checked", required=True),
    FieldSpec("W03", "drainage", Drainage, "Drainage", required=True),
    FieldSpec("W04", "wilting", Wilting, "Wilting", required=True),
    FieldSpec("W05", "wilting_timing", WiltingTiming, "When the wilting occurs"),
    FieldSpec("W06", "last_irrigation", LastIrrigation, "Last irrigation"),
    FieldSpec("W07", "rain_reached_soil", RainReachedSoil, "Rain that reached the soil (last 2 days)"),
    FieldSpec("W08", "irrigation_method", IrrigationMethod, "Irrigation method"),
    FieldSpec("W09", "air_temperature", AirTemperature, "Air temperature"),
    FieldSpec("W10", "humidity", Humidity, "Air humidity"),
    FieldSpec("W11", "sunlight", Sunlight, "Sunlight"),
    FieldSpec("W12", "wind", Wind, "Wind"),
    FieldSpec("W13", "mulch", Mulch, "Mulch"),
    FieldSpec("W14", "irrigation_problem", IrrigationProblem, "Irrigation problem"),
    FieldSpec("W15", "warning_signs", WarningSign, "Warning signs", multi=True),
)
FIELD_BY_CODE = {f.code: f for f in WATERING_FIELDS}


@dataclass(frozen=True)
class WateringInput:
    """One plant's answers. ``None`` = unanswered (never preselected)."""
    crop: Crop | None = None
    growing_system: GrowingSystem | None = None
    growth_stage: GrowthStage | None = None
    soil_type: SoilType | None = None
    root_zone_moisture: RootZoneMoisture | None = None
    moisture_check: MoistureCheck | None = None
    drainage: Drainage | None = None
    wilting: Wilting | None = None
    wilting_timing: WiltingTiming | None = None
    last_irrigation: LastIrrigation | None = None
    rain_reached_soil: RainReachedSoil | None = None
    irrigation_method: IrrigationMethod | None = None
    air_temperature: AirTemperature | None = None
    humidity: Humidity | None = None
    sunlight: Sunlight | None = None
    wind: Wind | None = None
    mulch: Mulch | None = None
    irrigation_problem: IrrigationProblem | None = None
    warning_signs: frozenset | None = None


@dataclass(frozen=True)
class ValidationIssue:
    field: str
    code: str       # MISSING | INVALID_VALUE | CONTRADICTION | HIDDEN_ANSWER_IGNORED | UNKNOWN_FIELD
    severity: str   # error | missing | info
    message: str


class InputValidationError(ValueError):
    def __init__(self, issues: Iterable[ValidationIssue]):
        self.issues = tuple(issues)
        super().__init__("; ".join(f"{i.field}: {i.message}" for i in self.issues))


def visible_fields(inp: WateringInput) -> frozenset:
    """Dependent questions. A hidden question's stored answer is stale and ignored."""
    hidden = set()
    if inp.wilting not in (Wilting.MILD, Wilting.SEVERE):
        hidden.add("W05")
    if inp.growing_system not in (GrowingSystem.OPEN_FIELD, GrowingSystem.SOIL_CONTAINER):
        hidden.add("W07")  # rain question only for rain-exposed growing conditions
    if not (inp.root_zone_moisture == RootZoneMoisture.DRY
            and inp.last_irrigation in (LastIrrigation.WITHIN_24H, LastIrrigation.ONE_TWO_DAYS)):
        hidden.add("W14")  # asked only when dry despite recent irrigation
    return frozenset(f.code for f in WATERING_FIELDS) - hidden


def parse_watering_input(raw: Mapping[str, Any]) -> tuple:
    """Raw answers (keyed by field code) -> (WateringInput, issues). Never raises on bad values."""
    if not isinstance(raw, Mapping):
        raise TypeError("answers must be a mapping of field code -> answer")
    issues: list = []
    values: dict = {}
    for key in raw:
        if key not in FIELD_BY_CODE:
            issues.append(ValidationIssue(str(key), "UNKNOWN_FIELD", "info", "Not a watering field; ignored."))
    for spec in WATERING_FIELDS:
        answer = raw.get(spec.code)
        if answer is None or answer == "" or (spec.multi and not isinstance(answer, str) and _is_empty(answer)):
            values[spec.attr] = None
            continue
        unknown = spec.enum.UNKNOWN
        if spec.multi:
            items = [answer] if isinstance(answer, (str, Choice)) else _as_list(answer)
            if items is None:
                issues.append(ValidationIssue(spec.code, "INVALID_VALUE", "error", "Expected a list of choices."))
                values[spec.attr] = frozenset({unknown})
                continue
            good, bad = [], []
            for item in items:
                try:
                    good.append(parse_choice(spec.enum, item))
                except ValueError:
                    bad.append(item)
            if bad:
                issues.append(ValidationIssue(spec.code, "INVALID_VALUE", "error",
                                              f"Unrecognised choice(s) {bad!r}; treated as not sure."))
            values[spec.attr] = frozenset(good) if good else frozenset({unknown})
        else:
            try:
                values[spec.attr] = parse_choice(spec.enum, answer)
            except ValueError:
                issues.append(ValidationIssue(spec.code, "INVALID_VALUE", "error",
                                              f"{answer!r} is not an allowed answer; treated as not sure."))
                values[spec.attr] = unknown
    return WateringInput(**values), tuple(issues)


def _as_list(answer: Any):
    try:
        return list(answer)
    except TypeError:
        return None


def _is_empty(answer: Any) -> bool:
    try:
        return len(answer) == 0
    except TypeError:
        return False
