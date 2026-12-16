"""Collects one row per structured case and writes the CSV evidence log after the run."""
from __future__ import annotations

from pathlib import Path

import pytest

from agriedge.evidence import summarize, write_evidence_log

LOG_PATH = Path(__file__).resolve().parent / "evidence" / "watering_evidence_log.csv"


@pytest.fixture(scope="session")
def evidence_rows(request):
    rows: list = []
    request.config._evidence_rows = rows
    return rows


def pytest_sessionfinish(session, exitstatus):
    rows = getattr(session.config, "_evidence_rows", None)
    if rows:
        rows.sort(key=lambda r: r["case_id"])
        write_evidence_log(rows, LOG_PATH)
        print(f"\nEvidence log: {LOG_PATH}  {summarize(rows)}")
