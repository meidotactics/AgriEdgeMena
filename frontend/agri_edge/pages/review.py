"""Submit the included assessments and open the results page."""
import streamlit as st

from .. import state, api
from ..components import T, app_bar, heading, chip, dock, esc, ctx_parts


def _submit() -> bool:
    ss = st.session_state
    if ss.get("watering_request_inflight"):
        return False
    ss.watering_error = None
    ss.nutrient_error = None

    # Disease: already predicted on disease page (real API). No re-submit here.
    if ss.answers.get("C01") == "tomato" and "disease" not in ss.skipped:
        if not (ss.photo and ss.disease_result):
            ss.disease_error = ss.disease_error or "prediction_required"
            state.go("disease")
            return False

    # Watering: real backend assessment
    if "watering" not in ss.skipped:
        ss.watering_request_inflight = True
        try:
            with st.spinner(T("submitting")):
                answers = api.build_watering_answers(ss.answers)
                ss.watering_result = api.assess_watering(answers, strict=False)
                ss.watering_error = None
        except Exception as exc:
            ss.watering_result = None
            ss.watering_error = str(exc)
            return False
        finally:
            ss.watering_request_inflight = False
    else:
        ss.watering_result = None
        ss.watering_error = None

    ss.nutrient_result = None
    if "nutrient" not in ss.skipped:
        try:
            with st.spinner(T("submitting")):
                answers = api.build_nutrient_answers(ss.answers)
                ss.nutrient_result = api.assess_nutrients(answers)
        except Exception as exc:
            ss.nutrient_error = str(exc)
            return False

    ss.scenario = None
    state.go("results")
    return True


def render() -> None:
    ss = st.session_state
    app_bar()
    heading(T("ready"), level="h-sm")
    heading(T("final_sub"), T("final_sub_text"), "h-lg")

    a = ss.answers
    water_required = ["W01", "W02", "W03", "W04"]
    if a.get("W04") in ("mild", "severe"):
        water_required.append("W05")
    nutrient_required = ["N01", "N09", "N11", "N14", "N15"]
    if a.get("N01") == "yes" or set(a.get("N03", [])) - {"green", "unsure"}:
        nutrient_required.extend(["N02", "N04"])
    ready = {"disease": bool(ss.photo and ss.disease_result),
             "watering": all(a.get(q) for q in water_required),
             "nutrient": all(a.get(q) for q in nutrient_required)}
    rows = ""
    for module, complete in ready.items():
        if module == "disease" and a.get("C01") != "tomato":
            badge = chip(T("not_applicable"), "skip")
        elif module in ss.skipped:
            badge = chip(T("skipped"), "skip")
        else:
            badge = chip(T("completed"), "ok") if complete else chip(T("needs_answers"), "warn")
        rows += f'<div class="row"><span class="t-sm">{esc(T("st_" + module))}</span>{badge}</div>'
    st.markdown(f'<div class="card"><div class="t-lg" style="margin-top:0">{esc(T("included"))}</div>{rows}</div>',
                unsafe_allow_html=True)

    ctx = " · ".join(ctx_parts(("C01", "C02", "C04")))
    st.markdown(f'<p class="body-md">{esc(T("skipped_note"))} {esc(T("crop"))}: {esc(ctx)}.</p>', unsafe_allow_html=True)

    submission_error = st.empty()
    if ss.get("disease_error") and "disease" not in ss.skipped and not ss.disease_result:
        st.error(T("disease_error"))

    p = dock(skip=False, next_label=T("submit"), next_key="submit")
    if p["back"]:
        state.go("nutrient")
    if p["next"]:
        _submit()
    if ss.get("nutrient_error") and "nutrient" not in ss.skipped:
        submission_error.error(T("nutrient_error"))
    elif ss.get("watering_error") and "watering" not in ss.skipped:
        submission_error.error(T("watering_error"))
