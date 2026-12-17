"""Session state, language helpers and wizard navigation."""
import streamlit as st

PAGES = ["context", "disease", "watering", "nutrient", "review", "results"]
STEP_OF_PAGE = {"disease": 1, "watering": 2, "nutrient": 3}


def init() -> None:
    ss = st.session_state
    ss.setdefault("page", "context")
    ss.setdefault("lang", "en")
    ss.setdefault("answers", {})          # qid -> value (str | list[str])
    ss.setdefault("photo", None)          # staged leaf photo bytes
    ss.setdefault("photo_mode", None)     # "camera" | "gallery" | None
    ss.setdefault("photo_meta", None)     # {"name": str, "size": int} of the staged photo
    ss.setdefault("photo_content_type", None)
    ss.setdefault("disease_result", None) # real /predict response
    ss.setdefault("disease_error", None)
    ss.setdefault("watering_result", None) # real watering assessment response
    ss.setdefault("watering_error", None)
    ss.setdefault("nutrient_result", None)
    ss.setdefault("nutrient_error", None)
    ss.setdefault("watering_request_inflight", False)
    ss.setdefault("skipped", set())       # {"disease", "watering", "nutrient"}
    ss.setdefault("errors", set())
    ss.setdefault("scenario", None)       # QA override on results page


def lang() -> str:
    return st.session_state.lang


def is_rtl() -> bool:
    return lang() == "ar"


def pick(d: dict) -> str:
    """Pick the active-language string from {'en': ..., 'ar': ...}."""
    return d[lang()]


def navigate(page: str, *, revisit=()) -> None:
    st.session_state.page = page
    st.session_state.revisit = set(revisit)
    st.session_state.errors = set()


def go(page: str, *, revisit=()) -> None:
    navigate(page, revisit=revisit)
    st.rerun()


def advance_check(module, action):
    index = PAGES.index(module)
    if action == "back":
        navigate(PAGES[index - 1])
        return
    skipped = st.session_state.skipped
    if action == "skip":
        skipped.add(module)
    else:
        skipped.discard(module)
    navigate(PAGES[index + 1])


def reset() -> None:
    keep = st.session_state.lang
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    init()
    st.session_state.lang = keep
