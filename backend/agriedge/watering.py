"""Pure watering assessment: observation -> rule evaluation -> result.

Design decisions (confirm with the leader):
 1. W01 = very wet triggers WR02 regardless of W02 (safety first).
 2. Order WR01, WR02, WR03, WR04 ... WR10, taken from the JSON priorities.
 3. WR07-WR09 need an adequately moist root zone; surface-only/unknown checks
    are caught earlier by WR03, so these rules never fire on surface evidence.
 4. Dry + severe wilt or a warning sign -> WR05 stays, but an expert-assessment
    step is placed FIRST (second after "Do not add water" for WR02).
 5. Answers are never guessed: invalid/contradictory/missing answers become
    UNKNOWN, are listed in ``validation_issues`` and ``missing_or_conflicting_fields``.
 6. Hidden dependent answers (e.g. W05 when W04 is "no") are ignored.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Mapping

from .knowledge import Message, Rule, load_knowledge
from .questionnaires import (
    FIELD_BY_CODE, UNKNOWN_CODE, WATERING_FIELDS, InputValidationError, MoistureCheck,
    RootZoneMoisture, ValidationIssue, WarningSign, WateringInput, parse_watering_input,
    visible_fields,
)
from .rule_engine import evaluate

_SCOPE_FIELDS = ("C01", "C02")
_CORE_FIELDS = ("C01", "C02", "W01", "W02", "W03", "W04", "W05")


@dataclass(frozen=True)
class Evidence:
    field: str
    value: str
    text: str


@dataclass(frozen=True)
class FieldIssue:
    field: str
    kind: str      # missing | unknown | insufficient_check | conflicting | invalid | contradiction | out_of_scope
    detail: str


@dataclass(frozen=True)
class WateringResult:
    status_id: str
    status: str
    matched_rule_ids: tuple
    observed_evidence: tuple
    missing_or_conflicting_fields: tuple
    context_warnings: tuple
    next_steps: tuple
    source_ids: tuple
    rule_version: str
    title: str = ""
    reason: str = ""
    caution: str = ""
    validation_issues: tuple = field(default_factory=tuple)

    def to_dict(self) -> dict:
        return asdict(self)

    def texts(self, *, include_evidence: bool = False) -> list:
        """All human-readable strings the farmer would see."""
        out = [self.title, self.reason, self.caution]
        out += [m.text for m in self.next_steps] + [m.text for m in self.context_warnings]
        if include_evidence:
            out += [e.text for e in self.observed_evidence]
        return [t for t in out if t]


# ---------------------------------------------------------------------------
# 1. Observation: typed input -> facts (+ validation issues)
# ---------------------------------------------------------------------------
def _build_facts(inp: WateringInput) -> tuple:
    issues: list = []
    visible = visible_fields(inp)
    facts: dict = {}
    for spec in WATERING_FIELDS:
        value = getattr(inp, spec.attr)
        if spec.code not in visible:
            if value is not None:
                issues.append(ValidationIssue(
                    spec.code, "HIDDEN_ANSWER_IGNORED", "info",
                    f"{spec.code} is only relevant after earlier answers; the stored answer was ignored."))
            facts[spec.code] = None
        elif spec.multi:
            facts[spec.code] = None
        elif value is None:
            if spec.required:
                issues.append(ValidationIssue(spec.code, "MISSING", "missing", f"{spec.code} was not answered."))
                facts[spec.code] = UNKNOWN_CODE
            else:
                facts[spec.code] = None
        else:
            facts[spec.code] = value.value

    # Contradiction: moisture "not checked" but "checked below the surface".
    if (inp.root_zone_moisture == RootZoneMoisture.UNKNOWN
            and inp.moisture_check == MoistureCheck.BELOW_SURFACE):
        issues.append(ValidationIssue(
            "W02", "CONTRADICTION", "error",
            "W01 says moisture was not checked, but W02 says it was checked below the surface."))
        facts["W02"] = UNKNOWN_CODE

    # W15 multi-select: "none" next to a sign is a contradiction. Reported signs are kept.
    signs = inp.warning_signs
    if signs:
        real = {s for s in signs if s not in (WarningSign.NONE, WarningSign.UNKNOWN)}
        if real:
            if WarningSign.NONE in signs:
                issues.append(ValidationIssue(
                    "W15", "CONTRADICTION", "error",
                    "'None' was selected together with a warning sign; the reported sign(s) were kept."))
            facts["W15"] = frozenset(s.value for s in real)
        elif WarningSign.NONE in signs and WarningSign.UNKNOWN in signs:
            issues.append(ValidationIssue(
                "W15", "CONTRADICTION", "error", "'None' and 'Not sure' were both selected; treated as not sure."))
            facts["W15"] = frozenset({UNKNOWN_CODE})
        else:
            facts["W15"] = frozenset(s.value for s in signs)
    return facts, issues


def _evidence(facts: Mapping[str, Any], only: tuple | None = None) -> tuple:
    out: list = []
    for spec in WATERING_FIELDS:
        if only and spec.code not in only:
            continue
        value = facts.get(spec.code)
        if value is None:
            continue
        values = sorted(value) if spec.multi else [value]
        for v in values:
            if v == UNKNOWN_CODE:
                continue
            out.append(Evidence(spec.code, v, f"{spec.title}: {spec.enum(v).label}"))
    return tuple(out)


def _field_issues(facts: Mapping[str, Any], issues: list, scope_only: bool) -> list:
    out: list = []

    def add(code: str, kind: str, detail: str):
        item = FieldIssue(code, kind, detail)
        if item not in out:
            out.append(item)

    for i in issues:
        if i.severity == "missing":
            add(i.field, "missing", i.message)
        elif i.severity == "error":
            add(i.field, "invalid" if i.code == "INVALID_VALUE" else "contradiction", i.message)
    
    # Don't report a field as unknown if it already has
    # a more specific validation issue (missing, invalid, etc.).
    reported_fields = {item.field for item in out}

    codes = _SCOPE_FIELDS if scope_only else _CORE_FIELDS
    for code in codes:
        value = facts.get(code)
        if value == UNKNOWN_CODE and code not in reported_fields:
            add(
                code,
                "unknown",
                f"{FIELD_BY_CODE[code].title}: not sure / not checked (kept as unknown)."
            )

    if scope_only:
        for code, ok in (("C01", facts.get("C01") == "tomato"), ("C02", facts.get("C02") in
                         load_knowledge().modules["watering"].scope["supported_systems"])):
            if not ok and facts.get(code) != UNKNOWN_CODE:
                add(code, "out_of_scope", f"{FIELD_BY_CODE[code].title} is outside the supported scope.")
    elif facts.get("W02") == "surface_only":
        add("W02", "insufficient_check", "Only the surface was checked; this does not show root-zone moisture.")
    return out


# ---------------------------------------------------------------------------
# 2. Rule evaluation + 3. Presentation data
# ---------------------------------------------------------------------------
def assess_watering(answers: Mapping[str, Any] | WateringInput, *, strict: bool = False) -> WateringResult:
    """Deterministic tomato watering assessment (pure: no I/O, no clock, no input mutation).

    ``strict=True`` raises InputValidationError on invalid or contradictory answers
    instead of treating them as "not sure".
    """
    parse_issues: tuple = ()
    if isinstance(answers, WateringInput):
        inp = answers
    else:
        inp, parse_issues = parse_watering_input(answers)

    facts, fact_issues = _build_facts(inp)
    issues = list(parse_issues) + fact_issues
    if strict:
        errors = [i for i in issues if i.severity == "error"]
        if errors:
            raise InputValidationError(errors)

    kb = load_knowledge()
    module = kb.modules["watering"]
    rule: Rule = next(r for r in module.primary_rules if evaluate(r.condition, facts))
    out_of_scope = rule.id == "WR01"

    source_ids = list(rule.source_ids)
    warnings: list = []
    steps: list = list(rule.steps)
    escalation: Message | None = None

    if rule.applies_context:
        for ctx in module.context_rules:
            if evaluate(ctx.condition, facts):
                warnings.append(ctx.warning)
                source_ids += ctx.source_ids
                if ctx.escalate and escalation is None:
                    escalation = ctx.escalation_step
        for cf in module.conflict_checks:
            if evaluate(cf.condition, facts) and rule.id not in cf.suppress_warning_for:
                warnings.append(cf.warning)
                source_ids += cf.source_ids
    if escalation is not None:
        steps.insert(1 if rule.pin_first_step else 0, escalation)

    if any(i.severity in ("error", "missing") for i in issues):
        warnings.append(Message(
            "VR.W1", "Some answers were missing, invalid or contradictory and were treated as 'not sure'. "
                     "Please correct them and run the check again."))

    gaps = _field_issues(facts, issues, out_of_scope)
    for cf in module.conflict_checks:
        if evaluate(cf.condition, facts):
            for code in cf.fields:
                item = FieldIssue(code, "conflicting", cf.detail)
                if item not in gaps:
                    gaps.append(item)

    evidence = _evidence(facts, _SCOPE_FIELDS if out_of_scope else None)

    return WateringResult(
        status_id=rule.id,
        status=rule.status,
        matched_rule_ids=(rule.id,),
        observed_evidence=evidence,
        missing_or_conflicting_fields=tuple(gaps),
        context_warnings=tuple(warnings),
        next_steps=tuple(steps),
        source_ids=tuple(dict.fromkeys(source_ids)),
        rule_version=module.rule_version,
        title=rule.title,
        reason=rule.reason,
        caution=rule.caution,
        validation_issues=tuple(issues),
    )
