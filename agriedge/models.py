"""Typed contracts and enums for Agri-Edge MENA V4.

Section 1: defines stable IDs and result contracts only.
No questionnaire logic or agronomic rules are implemented here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class Language(str, Enum):
    EN = "en"
    AR = "ar"


class Screen(str, Enum):
    SHARED_CONTEXT = "shared_context"
    DISEASE = "disease"
    WATERING = "watering"
    NUTRIENT = "nutrient"
    RESULTS = "results"


# Shared context (C01-C04)
class Crop(str, Enum):
    TOMATO = "tomato"
    OTHER = "other_crop"
    NOT_SURE = "not_sure"


class GrowingEnvironment(str, Enum):
    OPEN_FIELD = "open_field"
    SOIL_GREENHOUSE = "soil_greenhouse"
    SOIL_CONTAINER = "soil_container"
    HYDROPONIC = "hydroponic_soilless"
    NOT_SURE = "not_sure"


class GrowthStage(str, Enum):
    SEEDLING = "seedling"
    VEGETATIVE = "vegetative"
    FLOWERING = "flowering"
    FRUITING_RIPENING = "fruiting_ripening"
    NOT_SURE = "not_sure"


class SoilType(str, Enum):
    SANDY = "sandy"
    LOAMY = "loamy"
    CLAY = "clay"
    MIXED_OTHER = "mixed_other"
    NOT_SURE = "not_sure"


@dataclass
class SharedContext:
    """Shared plant/setup answers (C01-C04), reused for same plant/session."""

    crop: Crop | None = None
    growing_environment: GrowingEnvironment | None = None
    growth_stage: GrowthStage | None = None
    soil_type: SoilType | None = None

    def as_dict(self) -> dict[str, str | None]:
        return {
            "C01_crop": self.crop.value if self.crop else None,
            "C02_growing_environment": self.growing_environment.value if self.growing_environment else None,
            "C03_growth_stage": self.growth_stage.value if self.growth_stage else None,
            "C04_soil_type": self.soil_type.value if self.soil_type else None,
        }


# Watering question IDs (W01-W15) - values captured in Section 3.
class WateringQuestion(str, Enum):
    W01 = "W01"
    W02 = "W02"
    W03 = "W03"
    W04 = "W04"
    W05 = "W05"
    W06 = "W06"
    W07 = "W07"
    W08 = "W08"
    W09 = "W09"
    W10 = "W10"
    W11 = "W11"
    W12 = "W12"
    W13 = "W13"
    W14 = "W14"
    W15 = "W15"


# Nutrient question IDs (N01-N19) - values captured in Section 4.
class NutrientQuestion(str, Enum):
    N01 = "N01"
    N02 = "N02"
    N03 = "N03"
    N04 = "N04"
    N05 = "N05"
    N06 = "N06"
    N07 = "N07"
    N08 = "N08"
    N09 = "N09"
    N10 = "N10"
    N11 = "N11"
    N12 = "N12"
    N13 = "N13"
    N14 = "N14"
    N15 = "N15"
    N16 = "N16"
    N17 = "N17"
    N18 = "N18"
    N19 = "N19"


class AssessmentStatus(str, Enum):
    """Stable status IDs used by result contracts."""

    NOT_RUN = "not_run"
    NOT_INTEGRATED = "not_integrated"  # disease UI placeholder only
    UNSUPPORTED = "unsupported"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    CONFLICTING_EVIDENCE = "conflicting_evidence"
    PENDING_IMPLEMENTATION = "pending_implementation"


@dataclass
class AssessmentResult:
    """Common result contract (PDF Section 8)."""

    status_id: str
    matched_rule_ids: list[str] = field(default_factory=list)
    observed_evidence: list[str] = field(default_factory=list)
    missing_or_conflicting_fields: list[str] = field(default_factory=list)
    context_warnings: list[str] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    source_ids: list[str] = field(default_factory=list)
    rule_version: str = "v4.0-foundation"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status_id": self.status_id,
            "matched_rule_ids": list(self.matched_rule_ids),
            "observed_evidence": list(self.observed_evidence),
            "missing_or_conflicting_fields": list(self.missing_or_conflicting_fields),
            "context_warnings": list(self.context_warnings),
            "next_steps": list(self.next_steps),
            "source_ids": list(self.source_ids),
            "rule_version": self.rule_version,
        }
