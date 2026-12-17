"""Loads rules.json / references.json and validates them before the engine can run.

A malformed KB fails at import time (KnowledgeError), not silently at answer time.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from .rule_engine import validate_condition

KB_DIR = Path(__file__).resolve().parent.parent / "data" / "knowledge"


class KnowledgeError(RuntimeError):
    pass


@dataclass(frozen=True)
class Message:
    id: str
    text: str


@dataclass(frozen=True)
class Rule:
    id: str
    priority: int
    status: str
    title: str
    condition: dict
    reason: str
    steps: tuple
    caution: str
    source_ids: tuple
    version: str
    review_status: str
    applies_context: bool = True
    pin_first_step: bool = False


@dataclass(frozen=True)
class ContextRule:
    id: str
    title: str
    condition: dict
    warning: Message
    source_ids: tuple
    escalate: bool = False
    escalation_step: Message | None = None


@dataclass(frozen=True)
class ConflictCheck:
    id: str
    fields: tuple
    condition: dict
    detail: str
    warning: Message
    suppress_warning_for: tuple
    source_ids: tuple


@dataclass(frozen=True)
class ModuleKnowledge:
    rule_version: str
    scope: dict
    primary_rules: tuple
    context_rules: tuple
    conflict_checks: tuple


@dataclass(frozen=True)
class Knowledge:
    references: dict
    modules: dict


def _msg(d: dict) -> Message:
    return Message(d["id"], d["text"])


def _build_module(raw: dict) -> ModuleKnowledge:
    rules = tuple(sorted((
        Rule(
            id=r["id"], priority=r["priority"], status=r["status"], title=r["title"],
            condition=r["condition"], reason=r["reason"],
            steps=tuple(_msg(s) for s in r["steps"]), caution=r["caution"],
            source_ids=tuple(r["source_ids"]), version=r["version"], review_status=r["review_status"],
            applies_context=r.get("applies_context", True), pin_first_step=r.get("pin_first_step", False),
        ) for r in raw["primary_rules"]), key=lambda r: r.priority))
    ctx = tuple(ContextRule(
        id=c["id"], title=c["title"], condition=c["condition"], warning=_msg(c["warning"]),
        source_ids=tuple(c["source_ids"]), escalate=c.get("escalate", False),
        escalation_step=_msg(c["escalation_step"]) if "escalation_step" in c else None,
    ) for c in raw["context_rules"])
    cfs = tuple(ConflictCheck(
        id=c["id"], fields=tuple(c["fields"]), condition=c["condition"], detail=c["detail"],
        warning=_msg(c["warning"]), suppress_warning_for=tuple(c["suppress_warning_for"]),
        source_ids=tuple(c["source_ids"]),
    ) for c in raw["conflict_checks"])
    return ModuleKnowledge(raw["rule_version"], raw["scope"], rules, ctx, cfs)


def validate_module(module: ModuleKnowledge, allowed: dict, references: dict) -> list:
    """Structural checks used at load time and by the test-suite."""
    errs: list = []
    ids = [r.id for r in module.primary_rules] + [c.id for c in module.context_rules] \
        + [c.id for c in module.conflict_checks]
    if len(ids) != len(set(ids)):
        errs.append("duplicate rule ids")
    prios = [r.priority for r in module.primary_rules]
    if prios != list(range(1, len(prios) + 1)):
        errs.append(f"primary priorities must be 1..n without gaps, got {prios}")
    if module.primary_rules and module.primary_rules[-1].condition != {"always": True}:
        errs.append("last primary rule must be the unconditional fallback")
    for r in module.primary_rules:
        errs += validate_condition(r.condition, allowed, f"{r.id}.condition")
        if not r.steps or not r.reason or not r.caution:
            errs.append(f"{r.id}: needs reason, caution and at least one step")
        if not r.source_ids:
            errs.append(f"{r.id}: no source_ids")
    for c in module.context_rules:
        errs += validate_condition(c.condition, allowed, f"{c.id}.condition")
        if not c.source_ids:
            errs.append(f"{c.id}: no source_ids")
        if c.escalate and c.escalation_step is None:
            errs.append(f"{c.id}: escalate needs escalation_step")
    for c in module.conflict_checks:
        errs += validate_condition(c.condition, allowed, f"{c.id}.condition")
        if not c.source_ids:
            errs.append(f"{c.id}: no source_ids")
    cited = {s for r in module.primary_rules for s in r.source_ids}
    cited |= {s for c in module.context_rules for s in c.source_ids}
    cited |= {s for c in module.conflict_checks for s in c.source_ids}
    for sid in sorted(cited):
        ref = references.get(sid)
        if ref is None:
            errs.append(f"source {sid!r} is cited but not in references.json")
        elif not ref.get("verified") or not ref.get("title"):
            errs.append(f"source {sid!r} is cited but is an unfilled placeholder")
    return errs


@lru_cache(maxsize=1)
def load_knowledge() -> Knowledge:
    from .questionnaires import WATERING_FIELDS  # local import avoids a cycle

    try:
        rules_raw: Any = json.loads((KB_DIR / "rules.json").read_text(encoding="utf-8"))
        refs_raw: Any = json.loads((KB_DIR / "references.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise KnowledgeError(f"cannot load knowledge base: {exc}") from exc
    references = {r["id"]: r for r in refs_raw["references"]}
    modules = {name: _build_module(raw) for name, raw in rules_raw["modules"].items()}
    allowed = {f.code: {m.value for m in f.enum} for f in WATERING_FIELDS}
    errs = validate_module(modules["watering"], allowed, references)
    if errs:
        raise KnowledgeError("invalid watering knowledge base: " + "; ".join(errs))
    return Knowledge(references, modules)
