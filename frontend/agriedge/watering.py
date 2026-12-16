"""Watering assessment engine (WR01-WR10).

Section 1 foundation: pure function contract/stub only.
No agronomic rules are implemented yet.
"""

from __future__ import annotations

from agriedge.models import AssessmentResult, AssessmentStatus, SharedContext


def assess_watering(
    shared: SharedContext,
    answers: dict[str, object] | None = None,
) -> AssessmentResult:
    """Pure assessment function (no UI dependencies).

    Section 1: returns a pending/not-implemented result contract.
    Deterministic WR01-WR10 logic will be implemented in Section 3.
    """
    _ = (shared, answers)
    return AssessmentResult(
        status_id=AssessmentStatus.PENDING_IMPLEMENTATION.value,
        matched_rule_ids=[],
        observed_evidence=[],
        missing_or_conflicting_fields=[],
        context_warnings=["watering_engine_not_implemented"],
        next_steps=["complete_section_3"],
        source_ids=[],
        rule_version="v4.0-foundation",
    )
