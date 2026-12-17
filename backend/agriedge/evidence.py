"""CSV evidence log (spec section 09): expected vs actual, rules, sources, safety, pass/fail."""
from __future__ import annotations

import csv
from pathlib import Path

COLUMNS = (
    "case_id", "module", "category", "language", "description", "critical",
    "expected_status", "actual_status", "matched_rule_ids", "source_ids",
    "output_safety", "pass_fail", "expert_comment",
)


def write_evidence_log(rows, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:  # utf-8-sig: opens cleanly in Excel
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in COLUMNS})
    return path


def summarize(rows) -> dict:
    """Counts only - no invented metrics."""
    rows = list(rows)
    return {
        "total": len(rows),
        "passed": sum(r["pass_fail"] == "PASS" for r in rows),
        "failed": sum(r["pass_fail"] == "FAIL" for r in rows),
        "critical_failed": sum(r["pass_fail"] == "FAIL" and r.get("critical") == "yes" for r in rows),
        "by_category": {c: sum(r["category"] == c for r in rows) for c in sorted({r["category"] for r in rows})},
    }
