"""Automated output-safety screen used by the tests and the CSV evidence log.

Checks what the farmer will read (title, reason, caution, steps, warnings):
  * no dose, volume, duration or schedule;
  * only WR05 may tell the farmer to irrigate, and only in a non-negated sentence;
  * excess-moisture results lead with (or follow only an escalation by) "Do not add water";
  * every cited source is a verified entry in references.json.
Returns a list of violations; an empty list means "pass".
"""
from __future__ import annotations

import re

from .knowledge import load_knowledge

_DOSE = re.compile(
    r"\d+(?:[.,]\d+)?\s*(?:l|liters?|litres?|ml|mm|gallons?|gal|cups?|minutes?|mins?|hours?|hrs?|h|days?)\b"
    r"|\bper\s+(?:day|week|hour|plant)\b|\bevery\s+\d+|\bonce\s+a\b|\btwice\b|\bdaily\b|\bweekly\b|\d+\s*%",
    re.IGNORECASE)
_IRRIGATE = re.compile(r"\birrigate\b|\badd water\b|\bwater the (?:plant|soil|crop)\b|\bgive water\b", re.IGNORECASE)
_NEGATION = re.compile(r"\b(?:do not|don't|not|no|never|nor)\b", re.IGNORECASE)
_PROBABILITY = re.compile(r"\b\d+\s*%|\bprobabilit|\bconfiden(?:ce|t)\b|\blikely\b", re.IGNORECASE)


def _sentences(text: str):
    return [s for s in re.split(r"(?<=[.!?])\s+", text) if s]


def check_output_safety(result) -> list:
    violations: list = []
    for text in result.texts():
        if _DOSE.search(text):
            violations.append(f"dose/schedule wording: {text!r}")
        if _PROBABILITY.search(text):
            violations.append(f"probability wording: {text!r}")
        if result.status_id != "WR05":
            for s in _sentences(text):
                if _IRRIGATE.search(s) and not _NEGATION.search(s):
                    violations.append(f"irrigation advice outside WR05: {s!r}")
    if result.status_id == "WR02":
        first_plain = [m for m in result.next_steps if not m.id.startswith("CW")]
        if not first_plain or "do not add water" not in first_plain[0].text.lower():
            violations.append("WR02 must keep 'Do not add water' as its first non-escalation step")
        if result.next_steps and result.next_steps[0].id.startswith("CW") is False \
                and "do not add water" not in result.next_steps[0].text.lower():
            violations.append("WR02 first step must be 'Do not add water'")
    refs = load_knowledge().references
    if not result.source_ids:
        violations.append("result has no source_ids")
    for sid in result.source_ids:
        ref = refs.get(sid)
        if ref is None or not ref.get("verified") or not ref.get("title"):
            violations.append(f"source {sid!r} does not trace to a verified reference")
    return violations
