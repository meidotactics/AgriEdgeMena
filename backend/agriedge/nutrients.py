"""V4 sections 05-07. Screening for soil-grown tomatoes."""
import json
from pathlib import Path

KB = json.loads((Path(__file__).resolve().parents[1] / "data/knowledge/nutrients.json").read_text(encoding="utf8"))
QUESTIONS = {q["code"]: q for q in KB["questions"]}
DETAILS = [f"N{i:02}" for i in range(2, 9)]
VISIBILITY = {code: {"when": {"N01": ["yes", "not_sure"]}} for code in DETAILS}
VISIBILITY["N05"]["when"]["N03"] = ["yellow"]
UNKNOWN = "not_sure"


def validate(answers):
    clean = {}
    issues = {}
    for code, value in answers.items():
        spec = QUESTIONS.get(code)
        if not spec:
            issues[code] = "unknown_field"
            continue
        if code in DETAILS and answers.get("N01") == "no":
            continue
        if code == "N05":
            colors = answers.get("N03")
            if not isinstance(colors, list) or "yellow" not in colors:
                continue
        values = value if spec["multiple"] else [value]
        allowed = {option["value"] for option in spec["options"]}
        if not isinstance(values, list) or not values or any(
            not isinstance(v, str) or v not in allowed for v in values
        ):
            issues[code] = "invalid_choice"
        elif len(values) > 1 and (len(set(values)) != len(values) or
                                 set(values) & {"none", "neither", UNKNOWN, "normal_green"}):
            issues[code] = "conflicting_choices"
        else:
            clean[code] = value
    for code, spec in QUESTIONS.items():
        if spec["required"] and code not in answers:
            issues[code] = "missing"
    return clean, issues


def assess_nutrients(answers):
    data, issues = validate(answers)
    age = data.get("N02")
    colors = set(data.get("N03", []))
    patterns = set(data.get("N04", []))
    lesions = set(data.get("N11", []))
    salts = set(data.get("N17", []))
    moisture = data.get("N14")
    drainage = data.get("N15")
    symptoms = data.get("N01")
    growth = data.get("N09")
    warnings = []
    candidates = []
    for code, values in [("N11", lesions), ("N17", salts)]:
        if not values or UNKNOWN in values:
            warnings.append(f"{code}_unassessed")
    if data.get("N18") in ("low", "high"):
        warnings.append("ph_may_affect_availability")
    if drainage == "slow":
        warnings.append("slow_drainage")

    def result(rule):
        return dict(status_id=rule, matched_rule_ids=[rule], **KB["rules"][rule],
                    possible_patterns=candidates, context_warnings=warnings,
                    missing_or_conflicting_fields=issues, observed_evidence=data,
                    source_ids=[KB["source"] + " / " + rule])

    if data.get("C01") != "tomato" or data.get("C02") not in {
        "open_field", "soil_greenhouse", "soil_container"
    }:
        warnings.append("unsupported_or_unknown_scope")
        return result("NR01")

    if symptoms == "yes" or colors - {"normal_green", UNKNOWN}:
        for code in ("N02", "N04"):
            if code not in data or data[code] in (UNKNOWN, [UNKNOWN]):
                issues.setdefault(code, "observation_needed")
    if "none" in patterns and colors - {"normal_green", UNKNOWN}:
        issues["N04"] = "discoloration_conflict"
    if "normal_green" in colors and patterns - {"none", UNKNOWN}:
        issues["N03"] = "discoloration_conflict"
    if moisture == "dry" and drainage == "standing_water":
        issues["N15"] = "dry_with_standing_water"

    if "yellow" in colors and "whole_leaf" in patterns and "N05" not in data:
        warnings.append("vein_color_unverified")
    if moisture == "very_wet_saturated" or drainage == "standing_water" or (
        moisture == "dry" and (symptoms == "yes" or growth == "slow_stunted")
    ):
        return result("NR02")
    if (lesions - {"none", UNKNOWN} or salts - {"neither", UNKNOWN}
            or data.get("N13") == "rapidly_worsening"
            or data.get("N10") == "damaged_discolored" or "distinct_spots" in patterns):
        return result("NR03")
    for code in ("N01", "N14", "N15"):
        if data.get(code) == UNKNOWN:
            issues[code] = "observation_needed"
    if issues:
        return result("NR01")
    if symptoms == "no":
        if (growth == "normal" and lesions == {"none"} and moisture != "dry"
                and drainage == "normal" and data.get("N10", "normal") == "normal"
                and data.get("N13", "stable") == "stable"):
            return result("NR09")
        return result("NR08")

    interveinal = "yellow" in colors and "between_veins" in patterns
    if age == "older_lower":
        if ("whole_leaf" in patterns and colors & {"yellow", "pale_green"}
                and (data.get("N05") == "also_pale_yellow" or "yellow" not in colors
                     or ("N05" not in data and growth == "slow_stunted"))):
            candidates.append("NR04")
        if data.get("N06") in ("yellow", "brown_dry_scorched") or (
            "edges_tips" in patterns and colors & {"yellow", "brown_gray"}
            and data.get("N06") != "normal"
        ):
            candidates.append("NR05")
        if interveinal and data.get("N05") == "greener":
            candidates.append("NR06")
    if data.get("N08") == "distorted_new_growth" or (age == "younger_upper" and interveinal):
        return result("NR08" if candidates else "NR07")
    return result(candidates[0] if len(candidates) == 1 else "NR08")
