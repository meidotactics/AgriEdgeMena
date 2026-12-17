"""Nutrient Screening (N01–N19) with collapsible sections and conditional questions."""
from contextlib import contextmanager

import streamlit as st
from .. import state
from ..components import T, app_bar, heading, stepper, ask, dock, banner, esc, answered_count, clear

SEC1 = ["N01", "N02", "N03", "N04", "N05", "N06", "N07", "N08"]
SEC2 = ["N09", "N10"]
SEC3 = ["N11", "N12", "N13", "N14", "N15"]
SEC4 = ["N16", "N17", "N18", "N19"]


@contextmanager
def _section(n: int, title: str, qids: list[str], *, expanded=False, optional=False):
    tag = f' · {T("optional")}' if optional else ""
    with st.expander(f'{T("section")} 0{n}{tag} · {title}', key=f"nutrient_section_{n}",
                     expanded=expanded or bool(st.session_state.get("revisit", set()).intersection(qids)), on_change="rerun"):
        yield
        done = answered_count(qids)
        if done:
            st.caption(f"{done} {T('answered')}")


def _guide(title: str, body: str) -> None:
    with st.expander(title):
        st.markdown(f'<p class="body-md">{esc(body)}</p>', unsafe_allow_html=True)


def n11_conflict() -> bool:
    v = st.session_state.answers.get("N11", [])
    return "no" in v and any(x in v for x in ("dark", "fuzzy", "water"))


def _shared_observation(code, source_value, hint):
    ss = st.session_state
    inherited = ss.setdefault("inherited_observations", {})
    current = ss.answers.get(code)
    if code not in ss.answers or (code in inherited and current == inherited[code]):
        if current != source_value:
            ss.answers.pop(code, None)
            if source_value is not None:
                ss.answers[code] = source_value
            ss[f"w_{code}"] = source_value
        inherited[code] = source_value
    ask(code, hint=hint)
    if ss.answers.get(code) != inherited.get(code):
        inherited.pop(code, None)


def render() -> None:
    ss, A = st.session_state, st.session_state.answers
    app_bar(3)
    heading(T("n_title"), T("n_sub"), "h-lg")
    stepper(3)
    no_symptoms = False

    with _section(1, T("n_sec1"), SEC1, expanded=True):
        _guide(T("guide_symptoms"), T("guide_text"))
        ask("N01")
        no_symptoms = A.get("N01") == "no"   # read AFTER ask(): otherwise hiding lags one rerun behind the click
        if no_symptoms:
            banner(T("n01_skip"), "info")
            clear(*SEC1[1:])
        else:
            for q in ("N02", "N03"):
                ask(q)
            if "yellow" in A.get("N03", []):
                _guide(T("guide_yellow"), T("guide_uniform") + "\n" + T("guide_between"))
            ask("N04")
            if "yellow" in A.get("N03", []):
                ask("N05")
            else:
                clear("N05")
            for q in ("N06", "N07", "N08"):
                ask(q)

    with _section(2, T("n_sec2"), SEC2):
        for q in SEC2:
            ask(q)

    with _section(3, T("n_sec3"), SEC3, expanded="N11" in ss.errors):
        st.markdown(f'<p class="body-md">{esc(T("n_sec3_hint"))}</p>', unsafe_allow_html=True)
        if "N11" in ss.errors or n11_conflict():
            if n11_conflict():
                banner(T("n11_conflict"), "err")
        ask("N11")
        for q in ("N12", "N13"):
            ask(q)
        _shared_observation("N14", A.get("W01"), T("reuse_w12"))
        drainage = {"normal": "good", "slow": "slow", "standing": "standing", "unsure": "unsure"}
        _shared_observation("N15", drainage.get(A.get("W03")), T("reuse_w3"))

    # Design: Additional Information (N16–N19) is bypassed when N01 = No
    if no_symptoms:
        clear(*SEC4)
    else:
        with _section(4, T("n_sec4"), SEC4, optional=True):
            for q in SEC4:
                ask(q)

    dock(on_action=_navigate)


def _navigate(action):
    if action == "next" and n11_conflict():
        st.session_state.errors = {"N11"}
        return
    state.advance_check("nutrient", action)
