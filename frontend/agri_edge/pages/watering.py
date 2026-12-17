"""Watering Assessment (W01–W15)."""
import streamlit as st
from .. import state
from ..components import T, app_bar, heading, stepper, ask, dock, banner, esc, clear, ctx_parts

ADDL = ["W09", "W10", "W11", "W12", "W13"]   # W15 always visible; W14 conditional (see render)


def ctx_summary() -> str:
    return " · ".join(ctx_parts())


def render() -> None:
    ss, A = st.session_state, st.session_state.answers
    app_bar(2)
    heading(T("w_title"), T("w_sub"), "h-lg")
    stepper(2)

    st.markdown(
        f'<div class="card low"><div class="t-sm">{esc(T("ctx_title"))}</div>'
        f'<p class="body-md">{esc(T("ctx_reused"))} {esc(ctx_summary())}</p></div>', unsafe_allow_html=True)

    # Section A — root zone
    with st.container(key="card_wa"):
        heading(T("sec_a"), level="t-lg")
        banner(T("sec_a_hint"), "info")
        for q in ("W01", "W02", "W03"):
            ask(q)
    # Section B — plant condition (W05 only when wilting is observed)
    with st.container(key="card_wb"):
        heading(T("sec_b"), level="t-lg")
        ask("W04")
        if A.get("W04") in ("mild", "severe"):
            ask("W05")
        else:
            clear("W05")
    # W15 — warning signs stay reachable at all times
    with st.container(key="card_w15"):
        ask("W15")
    # Section C — watering history (W07 rain only for rain-exposed soil systems: open field/container)
    with st.container(key="card_wc"):
        heading(T("sec_c"), level="t-lg")
        ask("W06")
        if A.get("C02") in ("open_field", "container"):
            ask("W07")
        else:
            clear("W07")
        ask("W08")

    revisit_extra = ss.get("revisit", set()).intersection([*ADDL, "W14"])
    with st.expander(f'{T("addl")} · {T("optional")}', key="watering_extra",
                     expanded=bool(revisit_extra), on_change="rerun"):
        st.markdown(f'<p class="body-md">{esc(T("addl_sub"))}</p>', unsafe_allow_html=True)
        # W14 only when root zone is dry AND last irrigation was recent (canonical backend visibility)
        if A.get("W01") == "dry" and A.get("W06") in ("24h", "1_2d"):
            ask("W14")
        else:
            clear("W14")
        for q in ADDL:
            ask(q)

    st.markdown(f'<p class="body-sm">{esc(T("local_note"))}</p>', unsafe_allow_html=True)

    dock(on_action=lambda action: state.advance_check("watering", action))
