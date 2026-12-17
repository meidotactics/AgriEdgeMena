"""Safe evaluator for the executable conditions stored in rules.json.

Condition grammar (no eval, no free text):
    {"all": [cond, ...]}  {"any": [cond, ...]}  {"not": cond}  {"always": true}
    {"field": "W01", "eq": "dry"}
    {"field": "W01", "in": ["dry", "slightly_moist"]}
    {"field": "C02", "not_in": [...]}          {"field": "W04", "ne": "no"}
    {"field": "W15", "has_any": ["rapid_decline"]}     # multi-select fields
``facts`` maps field code -> str (single choice), frozenset[str] (multi) or None
(hidden / unanswered). A None fact never satisfies eq / in / has_any.
"""
from __future__ import annotations

from typing import Any, Mapping

LEAF_OPS = ("eq", "ne", "in", "not_in", "has_any")


def evaluate(cond: Mapping[str, Any], facts: Mapping[str, Any]) -> bool:
    if "always" in cond:
        return bool(cond["always"])
    if "all" in cond:
        return all(evaluate(c, facts) for c in cond["all"])
    if "any" in cond:
        return any(evaluate(c, facts) for c in cond["any"])
    if "not" in cond:
        return not evaluate(cond["not"], facts)
    value = facts.get(cond["field"])
    if "eq" in cond:
        return value is not None and value == cond["eq"]
    if "ne" in cond:
        return value != cond["ne"]
    if "in" in cond:
        return value is not None and value in cond["in"]
    if "not_in" in cond:
        return value not in cond["not_in"]
    if "has_any" in cond:
        return value is not None and bool(set(value) & set(cond["has_any"]))
    raise ValueError(f"Unsupported condition: {cond!r}")


def validate_condition(cond: Any, allowed: Mapping[str, set], path: str = "condition") -> list:
    """Return a list of structural problems (empty = executable and well-formed).

    ``allowed`` maps field code -> set of legal option values.
    """
    if not isinstance(cond, dict):
        return [f"{path}: must be an object, got {type(cond).__name__}"]
    errors: list = []
    if "always" in cond:
        return errors if isinstance(cond["always"], bool) else [f"{path}.always must be boolean"]
    for key in ("all", "any"):
        if key in cond:
            if not isinstance(cond[key], list) or not cond[key]:
                return [f"{path}.{key}: must be a non-empty list"]
            for i, sub in enumerate(cond[key]):
                errors += validate_condition(sub, allowed, f"{path}.{key}[{i}]")
            return errors
    if "not" in cond:
        return validate_condition(cond["not"], allowed, f"{path}.not")
    field = cond.get("field")
    if field not in allowed:
        return [f"{path}: unknown field {field!r}"]
    ops = [op for op in LEAF_OPS if op in cond]
    if len(ops) != 1:
        return [f"{path}: needs exactly one operator of {LEAF_OPS}"]
    op = ops[0]
    operand = cond[op]
    items = [operand] if op in ("eq", "ne") else operand
    if op not in ("eq", "ne") and not isinstance(operand, list):
        return [f"{path}.{op}: must be a list"]
    for item in items:
        if item not in allowed[field]:
            errors.append(f"{path}: {item!r} is not a legal value for {field}")
    return errors
