"""Reusable UI building blocks: app bar, stepper, question renderer, nav dock."""
import html
import streamlit as st

from . import state, icons
from .i18n import s
from .questions import QS, Q, label


def T(key: str, **kw) -> str:
    return s(key, state.lang(), **kw)


def esc(x: str) -> str:
    return html.escape(x).replace("\n", "<br>")


# ───────────── chrome ─────────────
def app_bar(step: int | None = None) -> None:
    right = f'<span class="step">{T("step_of", n=step)}</span>' if step else ""
    st.markdown(
        f'<div class="appbar"><span class="ico">{icons.eco()}</span>{T("app")}{right}</div>',
        unsafe_allow_html=True)


def language_switch() -> None:
    cur = "العربية" if state.lang() == "ar" else "English"
    choice = st.segmented_control("Language", ["English", "العربية"], default=cur,
                                  key="lang_ctl", label_visibility="collapsed")
    new = "ar" if choice == "العربية" else "en"
    if choice and new != state.lang():
        st.session_state.lang = new
        st.rerun()


def heading(title: str, sub: str | None = None, level: str = "h-md") -> None:
    st.markdown(f'<div class="{level}">{esc(title)}</div>' + (f'<p class="body-md">{esc(sub)}</p>' if sub else ""),
                unsafe_allow_html=True)


def stepper(active: int) -> None:
    names = [T("st_disease"), T("st_watering"), T("st_nutrient")]
    parts = []
    for i, name in enumerate(names, 1):
        cls = "done" if i < active else "active" if i == active else ""
        dot = icons.check() if i < active else str(i)
        parts.append(f'<div class="s {cls}"><span class="dot">{dot}</span>{esc(name)}</div>')
        if i < 3:
            parts.append(f'<div class="bar {"done" if i < active else ""}"></div>')
    st.markdown(f'<div class="stepper">{"".join(parts)}</div>', unsafe_allow_html=True)


def banner(text: str, kind: str = "info") -> None:
    st.markdown(f'<div class="banner {kind}">{esc(text)}</div>', unsafe_allow_html=True)


def chip(text: str, kind: str = "ok") -> str:
    return f'<span class="chip {kind}">{esc(text)}</span>'


# ───────────── questions ─────────────
def _prime(key: str, value) -> None:
    if key not in st.session_state and value is not None:
        st.session_state[key] = value


def _multi_changed(qid: str, changed: str) -> None:
    q = QS[qid]
    ss = st.session_state
    if not ss.get(f"w_{qid}_{changed}"):
        return
    if changed in q.exclusive:  # "None" / "Not sure" clear everything else
        for v, *_ in q.opts:
            if v != changed:
                ss[f"w_{qid}_{v}"] = False
    else:                        # a real choice clears the exclusive options
        for v in q.exclusive:
            ss[f"w_{qid}_{v}"] = False


def ask(qid: str, *, error: str | None = None, hint: str | None = None, default=None) -> None:
    """Render question `qid`, persisting its value in session_state.answers."""
    q: Q = QS[qid]
    lang, A = state.lang(), st.session_state.answers
    if qid not in A and default is not None:
        A[qid] = default
    text = q.ar if lang == "ar" else q.en
    labels = {v: (ar if lang == "ar" else en) for v, en, ar in q.opts}
    values = [v for v, *_ in q.opts]
    key = f"w_{qid}"
    with st.container(key=f"q_{qid}"):
        st.markdown(f'<div class="t-sm">{esc(text)}</div>' + (f'<p class="body-sm">{esc(hint)}</p>' if hint else ""),
                    unsafe_allow_html=True)
        if q.kind == "radio":
            _prime(key, A.get(qid))
            val = st.radio(text, values, index=None, key=key, format_func=labels.get, label_visibility="collapsed")
            if val is None:
                A.pop(qid, None)
            else:
                A[qid] = val
        elif q.kind == "select":
            _prime(key, A.get(qid))
            ph = q.placeholder[1] if lang == "ar" else q.placeholder[0]
            val = st.selectbox(text, values, index=None, key=key, format_func=labels.get,
                               placeholder=ph, label_visibility="collapsed")
            if val is None:
                A.pop(qid, None)
            else:
                A[qid] = val
        else:  # multi
            chosen = A.get(qid, [])
            for v in values:
                _prime(f"{key}_{v}", v in chosen)
                st.checkbox(labels[v], key=f"{key}_{v}", on_change=_multi_changed, args=(qid, v))
            A[qid] = [v for v in values if st.session_state.get(f"{key}_{v}")]
            if not A[qid]:
                A.pop(qid)
        if error:
            st.markdown(f'<div class="err-text">{esc(error)}</div>', unsafe_allow_html=True)


def clear(*qids: str) -> None:
    """Drop answers AND their widget state so a re-revealed question starts empty."""
    ss = st.session_state
    for qid in qids:
        ss.answers.pop(qid, None)
        for k in [k for k in ss.keys() if k == f"w_{qid}" or k.startswith(f"w_{qid}_")]:
            del ss[k]


def ctx_parts(qids=("C01", "C02", "C03", "C04")) -> list[str]:
    """Shared-context labels for summaries; soil type reads 'Loamy soil' like the design."""
    a, lg = st.session_state.answers, state.lang()
    out = []
    for q in qids:
        if q not in a:
            continue
        txt = label(QS[q].opts, a[q], lg)
        if q == "C04" and a[q] in ("sandy", "loamy", "clay"):
            txt += T("soil_suffix")
        out.append(txt)
    return out


def answered_count(qids: list[str]) -> int:
    return sum(1 for q in qids if st.session_state.answers.get(q))


# ───────────── navigation dock ─────────────
def dock(*, back: bool = True, skip: bool = True, next_label: str | None = None,
         next_key: str = "next", on_action=None) -> dict:
    """Sticky bottom dock. Equal-width pill buttons (Back / Skip / Next) like the design;
    a lone button (e.g. Continue) spans the full width. Returns which buttons were pressed."""
    pressed = {"back": False, "skip": False, "next": False}
    n = 1 + int(back) + int(skip)
    with st.container(key="dock"):
        cols = st.columns(n) if n > 1 else [st.container()]
        i = 0
        if back:
            pressed["back"] = cols[i].button(T("back"), key="dock_back", width="stretch",
                                             on_click=on_action, args=("back",))
            i += 1
        if skip:
            pressed["skip"] = cols[i].button(T("skip"), key="dock_skip", type="tertiary", width="stretch",
                                             on_click=on_action, args=("skip",))
            i += 1
        pressed["next"] = cols[i].button(next_label or T("next"), key=f"dock_{next_key}",
                                         type="primary", width="stretch", on_click=on_action, args=("next",))
    return pressed
