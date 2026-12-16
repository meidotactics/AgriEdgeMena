"""Nutrient screening engine (NR01-NR09).

Section 1 foundation: pure function contract/stub only.
No agronomic rules are implemented yet.
"""

from __future__ import annotations

from agriedge.models import AssessmentResult, AssessmentStatus, SharedContext


def assess_nutrients(
    shared: SharedContext,
    answers: dict[str, object] | None = None,
) -> AssessmentResult:
    """Pure assessment function (no UI dependencies).

    Section 1: returns a pending/not-implemented result contract.
    Deterministic NR01-NR09 logic will be implemented in Section 4.
    """
    _ = (shared, answers)
    return AssessmentResult(
        status_id=AssessmentStatus.PENDING_IMPLEMENTATION.value,
        matched_rule_ids=[],
        observed_evidence=[],
        missing_or_conflicting_fields=[],
        context_warnings=["nutrient_engine_not_implemented"],
        next_steps=["complete_section_4"],
        source_ids=[],
        rule_version="v4.0-foundation",
    )
