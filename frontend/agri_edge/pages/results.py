"""Farmer-facing results for the submitted assessments."""
import streamlit as st

from .. import state, watering_ar
from ..components import T, app_bar, heading, esc
from ..questions import QS, label
from .disease import render_photo_result


def _items(texts):
    return "".join(f"<li>{esc(text)}</li>" for text in texts if text)


def _card(section, title, explanation="", steps=()):
    actions = ""
    if steps:
        actions = (f'<div class="t-sm">{esc(T("r_next"))}</div>'
                   f'<ul class="body-md">{_items(steps)}</ul>')
    st.html(f'<section class="card"><div class="t-sm">{esc(T(section))}</div>'
            f'<h3 class="h-sm">{esc(title)}</h3>'
            + (f'<p class="body-md">{esc(explanation)}</p>' if explanation else "")
            + actions + '</section>')


def _edit_questions(page, codes):
    fields = list(dict.fromkeys(code for code in codes if code in QS))
    if not fields:
        return
    questions = [QS[code].ar if state.is_rtl() else QS[code].en for code in fields]
    st.html(f'<div class="t-sm">{esc(T("recheck_answers"))}</div>'
            f'<ul class="body-md">{_items(questions)}</ul>')
    if st.button(T("edit_answers"), key=f"edit_{page}"):
        state.go("context" if fields[0].startswith("C") else page, revisit=fields)


def _watering(body):
    result = body.get("result", body)
    title, reason = result["title"], result.get("reason", "")
    caution = result.get("caution", "")
    messages = {}
    if state.is_rtl():
        title, reason, caution = watering_ar.FINDINGS.get(result["status_id"], (title, reason, caution))
        messages = watering_ar.MESSAGES
    elif result["status_id"] == "WR05":
        title, reason = T("dry_title"), T("dry_reason")
    steps = [messages.get(s.get("id"), s["text"]) for s in result.get("next_steps", [])]
    _card("m_watering", title, reason, steps)
    _edit_questions("watering", (i["field"] for i in result.get("missing_or_conflicting_fields", [])))
    notes = [messages.get(w.get("id"), w["text"]) for w in result.get("context_warnings", []) if w.get("text")]
    if caution:
        notes.append(caution)
    if notes:
        with st.expander(T("watering_notes")):
            st.html(f'<ul class="body-md">{_items(notes)}</ul>')


def _nutrient(result, answers):
    arabic = state.is_rtl()
    title = result["title_ar" if arabic else "title"]
    next_step = result["next_step_ar" if arabic else "next_step"]
    if result["status_id"] == "NR01" and result.get("missing_or_conflicting_fields"):
        title = T("nutrient_recheck")
        next_step = T("review_observations")
    elif result["status_id"] == "NR08":
        title = T("mixed_signs")
    elif result["status_id"] == "NR09":
        title = T("no_clear_signs")
    _card("m_nutrients", title, steps=[next_step])

    issues = result.get("missing_or_conflicting_fields", {})
    _edit_questions("nutrient", issues)

    notes = [T(w) for w in result.get("context_warnings", []) if w in NUTRIENT_WARNINGS]
    observations = []
    for code in result.get("observed_evidence", {}):
        if code not in QS or code not in answers:
            continue
        q = QS[code]
        values = answers[code] if isinstance(answers[code], list) else [answers[code]]
        labels = [label(q.opts, v, state.lang()) for v in values]
        answer = ("، " if arabic else ", ").join(labels)
        observations.append(f'{q.ar if arabic else q.en} {answer}')
    if notes or observations:
        with st.expander(T("nutrient_notes")):
            st.html(f'<ul class="body-md">{_items(notes + observations)}</ul>')


NUTRIENT_WARNINGS = {"N11_unassessed", "N17_unassessed", "ph_may_affect_availability",
                     "slow_drainage", "unsupported_or_unknown_scope", "vein_color_unverified"}


def render():
    ss = st.session_state
    app_bar()
    heading(T("r_title"), level="h-lg")
    has_photo_result = ss.answers.get("C01") == "tomato" and ss.disease_result and "disease" not in ss.skipped
    if has_photo_result:
        render_photo_result(ss.disease_result, ss.photo)
    water = ss.watering_result if "watering" not in ss.skipped else None
    nutrient = ss.nutrient_result["result"] if ss.nutrient_result and "nutrient" not in ss.skipped else None
    water_out = bool(water and water.get("result", water)["status_id"] == "WR01")
    nutrient_out = bool(nutrient and "unsupported_or_unknown_scope" in nutrient.get("context_warnings", []))
    if water_out or nutrient_out:
        section = "scope_both" if water_out and nutrient_out else ("m_watering" if water_out else "m_nutrients")
        crop, system = ss.answers.get("C01"), ss.answers.get("C02")
        reasons = []
        if crop == "other":
            reasons.append(T("scope_other"))
        elif crop != "tomato":
            reasons.append(T("scope_crop_unknown"))
        if system == "hydroponic":
            reasons.append(T("scope_soilless"))
        elif system not in {"open_field", "greenhouse", "container"}:
            reasons.append(T("scope_system_unknown"))
        _card(section, T("scope_title"), " ".join(reasons))
        if st.button(T("scope_edit"), key="edit_growing_details"):
            state.go("context")
    if water and not water_out:
        _watering(water)
    if nutrient and not nutrient_out:
        _nutrient(nutrient, ss.answers)
    names = [T(k) for module, k in (("disease", "m_disease"), ("watering", "m_watering"),
                                     ("nutrient", "m_nutrients")) if module in ss.skipped]
    if names:
        st.caption(T("skipped") + " · " + ("، " if state.is_rtl() else ", ").join(names))
    if has_photo_result or (water and not water_out) or (nutrient and not nutrient_out):
        st.caption(T("r_disclaimer"))
    if st.button(T("r_restart"), type="primary", width="stretch", key="restart"):
        state.reset()
        st.rerun()
