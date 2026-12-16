"""Questionnaire schemas and session-state helpers.

Section 1 foundation: defines stable option sets for shared context (C01-C04)
and creates empty state containers for later sections. No assessment logic.
"""

from __future__ import annotations

from agriedge.i18n import q_text
from agriedge.models import (
    Crop,
    GrowingEnvironment,
    GrowthStage,
    Language,
    SharedContext,
    SoilType,
)

# Stable option order follows Figma / PDF.
C01_OPTIONS = [Crop.TOMATO, Crop.OTHER, Crop.NOT_SURE]
C02_OPTIONS = [
    GrowingEnvironment.OPEN_FIELD,
    GrowingEnvironment.SOIL_GREENHOUSE,
    GrowingEnvironment.SOIL_CONTAINER,
    GrowingEnvironment.HYDROPONIC,
    GrowingEnvironment.NOT_SURE,
]
C03_OPTIONS = [
    GrowthStage.SEEDLING,
    GrowthStage.VEGETATIVE,
    GrowthStage.FLOWERING,
    GrowthStage.FRUITING_RIPENING,
    GrowthStage.NOT_SURE,
]
C04_OPTIONS = [
    SoilType.SANDY,
    SoilType.LOAMY,
    SoilType.CLAY,
    SoilType.MIXED_OTHER,
    SoilType.NOT_SURE,
]


def option_label(question_id: str, value: str, lang: Language) -> str:
    return q_text(question_id, value, lang)


def shared_context_complete(ctx: SharedContext) -> bool:
    return all(
        [
            ctx.crop is not None,
            ctx.growing_environment is not None,
            ctx.growth_stage is not None,
            ctx.soil_type is not None,
        ]
    )


def shared_context_summary(ctx: SharedContext, lang: Language) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    mapping = [
        ("C01", ctx.crop.value if ctx.crop else None),
        ("C02", ctx.growing_environment.value if ctx.growing_environment else None),
        ("C03", ctx.growth_stage.value if ctx.growth_stage else None),
        ("C04", ctx.soil_type.value if ctx.soil_type else None),
    ]
    for qid, value in mapping:
        label = q_text(qid, "label", lang)
        answer = q_text(qid, value, lang) if value else "—"
        rows.append((label, answer))
    return rows
