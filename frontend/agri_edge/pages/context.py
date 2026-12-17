"""Shared Context (C01–C04)."""
import streamlit as st
from .. import state
from ..components import T, app_bar, heading, ask, dock


def render() -> None:
    app_bar()
    heading(T("common_q"), level="h-lg")
    err = st.session_state.errors
    with st.container(key="card_ctx"):
        for qid in ("C01", "C02", "C03", "C04"):
            ask(qid, error=T("select_err") if qid in err else None)

    if dock(back=False, skip=False, next_label=T("continue_disease"), next_key="ctx")["next"]:
        missing = {q for q in ("C01", "C02", "C03", "C04") if q not in st.session_state.answers}
        if missing:
            st.session_state.errors = missing
            st.rerun()
        if st.session_state.answers["C01"] != "tomato":
            st.session_state.disease_result = None
            st.session_state.disease_error = None
        state.go("disease")
