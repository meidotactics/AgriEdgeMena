"""Result rendering helpers.

Section 1 foundation: simple mapping of status IDs to display labels.
No advice generation or agronomic content is produced.
"""

from __future__ import annotations

from agriedge.models import AssessmentResult, Language


STATUS_LABELS = {
    "en": {
        "not_run": "Not run",
        "not_integrated": "Not integrated yet",
        "unsupported": "Unsupported",
        "insufficient_evidence": "Insufficient evidence",
        "conflicting_evidence": "Conflicting evidence",
        "pending_implementation": "Pending implementation",
    },
    "ar": {
        "not_run": "لم يتم التشغيل",
        "not_integrated": "غير مفعّل بعد",
        "unsupported": "غير مدعوم",
        "insufficient_evidence": "أدلة غير كافية",
        "conflicting_evidence": "أدلة متعارضة",
        "pending_implementation": "بانتظار التنفيذ",
    },
}


def status_label(result: AssessmentResult | None, lang: Language) -> str:
    if result is None:
        return STATUS_LABELS[lang.value]["not_run"]
    return STATUS_LABELS[lang.value].get(result.status_id, result.status_id)
