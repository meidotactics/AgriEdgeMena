"""Agri-Edge MENA V4 - Streamlit application shell (Section 1).

Figma reference: Agri-Edge MENA.figcraft (canonical).
Implements navigation/shell only. No assessment logic.
"""

from __future__ import annotations

import streamlit as st

from agriedge.i18n import MAIN_STEPS, ORDERED_STEPS, is_rtl, t
from agriedge.models import (
    AssessmentResult,
    AssessmentStatus,
    Crop,
    GrowingEnvironment,
    GrowthStage,
    Language,
    Screen,
    SharedContext,
    SoilType,
)
from agriedge.nutrients import assess_nutrients
from agriedge.questionnaires import (
    C01_OPTIONS,
    C02_OPTIONS,
    C03_OPTIONS,
    C04_OPTIONS,
    option_label,
    shared_context_summary,
)
from agriedge.ui import (
    inject_css,
    render_brand_header,
    render_notice,
    render_page_title,
    render_section_header,
    render_status,
    render_stepper,
    render_summary_rows,
)
from agriedge.watering import assess_watering


APP_TITLE = "Agri-Edge MENA"


def init_state() -> None:
    defaults = {
        "lang": Language.EN,
        "screen": Screen.SHARED_CONTEXT,
        "shared_context": SharedContext(),
        "disease_image_name": None,
        "disease_acknowledged": False,  # UI-only; no analysis
        "watering_answers": {},
        "nutrient_answers": {},
        "watering_result": None,
        "nutrient_result": None,
        "disease_result": AssessmentResult(
            status_id=AssessmentStatus.NOT_INTEGRATED.value,
            context_warnings=["disease_module_not_integrated"],
            next_steps=["await_future_integration"],
            rule_version="v4.0-foundation",
        ),
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def get_lang() -> Language:
    lang = st.session_state.get("lang", Language.EN)
    return lang if isinstance(lang, Language) else Language(lang)


def set_screen(screen: Screen) -> None:
    st.session_state.screen = screen


def go_next() -> None:
    current = st.session_state.screen
    idx = ORDERED_STEPS.index(current)
    if idx < len(ORDERED_STEPS) - 1:
        st.session_state.screen = ORDERED_STEPS[idx + 1]


def go_back() -> None:
    current = st.session_state.screen
    idx = ORDERED_STEPS.index(current)
    if idx > 0:
        st.session_state.screen = ORDERED_STEPS[idx - 1]


def render_language_toggle(lang: Language) -> None:
    # Compact toggle; preserves Figma bilingual requirement.
    label = t("language", lang)
    choice = st.radio(
        label,
        options=[Language.EN.value, Language.AR.value],
        format_func=lambda v: t("lang_en", Language.EN) if v == Language.EN.value else t("lang_ar", Language.AR),
        horizontal=True,
        key="lang_toggle",
        label_visibility="collapsed",
    )
    selected = Language(choice)
    if selected != st.session_state.lang:
        st.session_state.lang = selected
        st.rerun()


def render_footer_nav(lang: Language, *, show_back: bool = True, show_skip: bool = False, next_label: str | None = None, next_disabled: bool = False, next_kind: str = "primary") -> None:
    # Figma dock: white bar, top border, 3 actions. Functional Streamlit buttons styled to match.
    st.markdown('<div class="footer-note">' + t("footer_note", lang) + '</div>', unsafe_allow_html=True)
    rtl = is_rtl(lang)
    back_label = t("back", lang)
    skip_label = t("skip", lang)
    nxt = next_label or t("next", lang)

    # Figma order: EN [Back][Skip][Next], AR [Next][Skip][Back] (visual)
    if rtl:
        slots = [("next", nxt, "primary", next_disabled), ("skip", skip_label, "secondary", False), ("back", back_label, "secondary", False)]
    else:
        slots = [("back", back_label, "secondary", False), ("skip", skip_label, "secondary", False), ("next", nxt, "primary", next_disabled)]

    st.markdown('<div class="dock-marker"></div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for col, (kind, label, bkind, disabled) in zip(cols, slots):
        with col:
            if kind == "back" and show_back:
                txt = (label + " →") if rtl else ("← " + label)
                if st.button(txt, key=f"back_{st.session_state.screen.value}", use_container_width=True):
                    go_back(); st.rerun()
            elif kind == "skip" and show_skip:
                if st.button(label, key=f"skip_{st.session_state.screen.value}", use_container_width=True):
                    go_next(); st.rerun()
            elif kind == "next":
                txt = label
                if next_label in (None, t('next', lang)):
                    txt = ("← " + label) if rtl else (label + " →")
                if st.button(txt, key=f"next_{st.session_state.screen.value}", type="primary", use_container_width=True, disabled=disabled):
                    if st.session_state.screen != Screen.RESULTS:
                        go_next(); st.rerun()
            else:
                st.markdown("<div style='height:48px'></div>", unsafe_allow_html=True)


def render_shared_context(lang: Language) -> None:
    render_brand_header(lang)
    render_page_title(t("shared_title", lang), t("shared_subtitle", lang))
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("shared_title", lang), icon="list")

    ctx: SharedContext = st.session_state.shared_context

    # C01
    c01_labels = [option_label("C01", o.value, lang) for o in C01_OPTIONS]
    c01_values = [o.value for o in C01_OPTIONS]
    c01_index = c01_values.index(ctx.crop.value) if ctx.crop and ctx.crop.value in c01_values else None
    c01 = st.radio(
        option_label("C01", "label", lang),
        options=c01_values,
        format_func=lambda v: option_label("C01", v, lang),
        index=c01_index,
        key="c01_radio",
    )
    ctx.crop = Crop(c01) if c01 else None

    # C02
    c02_values = [o.value for o in C02_OPTIONS]
    c02_labels = {o.value: option_label("C02", o.value, lang) for o in C02_OPTIONS}
    c02_current = ctx.growing_environment.value if ctx.growing_environment else None
    c02 = st.selectbox(
        option_label("C02", "label", lang),
        options=c02_values,
        index=c02_values.index(c02_current) if c02_current in c02_values else None,
        format_func=lambda v: c02_labels[v],
        placeholder=option_label("C02", "placeholder", lang),
        key="c02_select",
    )
    ctx.growing_environment = GrowingEnvironment(c02) if c02 else None

    # C03
    c03_values = [o.value for o in C03_OPTIONS]
    c03_labels = {o.value: option_label("C03", o.value, lang) for o in C03_OPTIONS}
    c03_current = ctx.growth_stage.value if ctx.growth_stage else None
    c03 = st.selectbox(
        option_label("C03", "label", lang),
        options=c03_values,
        index=c03_values.index(c03_current) if c03_current in c03_values else None,
        format_func=lambda v: c03_labels[v],
        placeholder=option_label("C03", "placeholder", lang),
        key="c03_select",
    )
    ctx.growth_stage = GrowthStage(c03) if c03 else None

    # C04
    c04_values = [o.value for o in C04_OPTIONS]
    c04_index = c04_values.index(ctx.soil_type.value) if ctx.soil_type and ctx.soil_type.value in c04_values else None
    c04 = st.radio(
        option_label("C04", "label", lang),
        options=c04_values,
        format_func=lambda v: option_label("C04", v, lang),
        index=c04_index,
        key="c04_radio",
    )
    ctx.soil_type = SoilType(c04) if c04 else None

    st.session_state.shared_context = ctx
    st.markdown("</div>", unsafe_allow_html=True)

    render_footer_nav(lang, show_back=False, show_skip=False, next_label=( "Continue to Disease Classification" if lang==Language.EN else "المتابعة إلى تصنيف الأمراض"))


def render_disease(lang: Language) -> None:
    render_brand_header(lang, step_current=1, step_total=3)
    render_page_title(t("disease_title", lang), t("disease_subtitle", lang))
    render_stepper(Screen.DISEASE, lang)
    render_notice(t("not_integrated", lang), t("disease_notice", lang))

    # UI-only placeholder. No model, no prediction, no simulated result.
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("disease_photo_title", lang), icon="image")

    uploaded = st.file_uploader(
        t("disease_upload_label", lang),
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=False,
        key="disease_upload",
        help=t("disease_upload_help", lang),
        label_visibility="collapsed",
    )

    if uploaded is not None:
        st.session_state.disease_image_name = uploaded.name
        st.markdown('<div class="photo-card">', unsafe_allow_html=True)
        st.markdown(
            f'''<div class="photo-head">
  <div class="photo-head-left"><div class="section-icon" style="width:17px;height:17px;color:#1F6E43">◌</div><div class="photo-head-title">{t("disease_selected_title", lang)}</div></div>
  <div class="small-muted" style="font-size:12px">{t("disease_selected_badge", lang)}</div>
</div>''',
            unsafe_allow_html=True,
        )
        st.image(uploaded, use_container_width=True)
        st.markdown(f"<div class='small-muted' style='margin-top:8px'>{t('disease_selected', lang)}: {uploaded.name}</div>", unsafe_allow_html=True)
        if st.button(t("disease_clear", lang), key="clear_disease_image", use_container_width=True):
            st.session_state.disease_image_name = None
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.session_state.disease_image_name = None
        st.markdown(
            f'''<div class="upload-card">
  <div class="upload-icon">
    <svg width="26" height="26" viewBox="0 0 24 24" fill="none"><path d="M12 16V4m0 0 4 4m-4-4-4 4" stroke="#153328" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 20h16" stroke="#153328" stroke-width="1.8" stroke-linecap="round"/></svg>
  </div>
  <div class="upload-title">{t("disease_add_photo", lang)}</div>
  <div class="small-muted" style="text-align:center;margin-bottom:12px">{t("disease_empty_hint", lang)}</div>
</div>''',
            unsafe_allow_html=True,
        )

    # Explicit non-result status (no simulation)
    st.markdown("<div style='margin-top:8px'>", unsafe_allow_html=True)
    render_status(st.session_state.disease_result, lang)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    render_footer_nav(lang, show_back=True, show_skip=True)


def render_module_placeholder(lang: Language, *, screen: Screen, title_key: str, subtitle_key: str, step_current: int) -> None:
    render_brand_header(lang, step_current=step_current, step_total=3)
    render_page_title(t(title_key, lang), t(subtitle_key, lang))
    render_stepper(screen, lang)

    # Shared context summary (reused for same plant/session) - display only.
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("shared_summary", lang), icon="list")
    render_summary_rows(shared_context_summary(st.session_state.shared_context, lang))
    st.markdown(f"<div class='small-muted' style='margin-top:10px'>{t('context_edit', lang)}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("coming_soon", lang), icon="results")
    st.markdown(f"<div class='small-muted'>{t('placeholder_body', lang)}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


def render_watering(lang: Language) -> None:
    render_module_placeholder(lang, screen=Screen.WATERING, title_key="watering_title", subtitle_key="watering_subtitle", step_current=2)
    render_footer_nav(lang, show_back=True, show_skip=True)


def render_nutrient(lang: Language) -> None:
    render_module_placeholder(lang, screen=Screen.NUTRIENT, title_key="nutrient_title", subtitle_key="nutrient_subtitle", step_current=3)
    # Final step in this foundation uses Next to go to Results (no submission/analysis).
    render_footer_nav(lang, show_back=True, show_skip=True, next_label=t("next", lang))


def render_results(lang: Language) -> None:
    render_brand_header(lang)
    render_page_title(t("results_title", lang), t("results_subtitle", lang))

    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("results_title", lang), icon="▣")
    st.markdown(f"<div class='small-muted'>{t('results_no_result', lang)}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # Disease
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("results_disease", lang), icon="◌")
    render_status(st.session_state.disease_result, lang)
    st.markdown(f"<div class='small-muted' style='margin-top:10px'>{t('disease_notice', lang)}</div>", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    # Watering
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("results_watering", lang), icon="◌")
    render_status(st.session_state.watering_result, lang)
    st.markdown("</div>", unsafe_allow_html=True)

    # Nutrient
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    render_section_header(t("results_nutrient", lang), icon="◌")
    render_status(st.session_state.nutrient_result, lang)
    st.markdown("</div>", unsafe_allow_html=True)

    # Navigation only (no analysis). Keep shell behavior.
    render_footer_nav(lang, show_back=True, show_skip=False, next_label=t("submit", lang), next_disabled=True)


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, page_icon="🌿", layout="centered", initial_sidebar_state="collapsed")
    init_state()
    lang = get_lang()
    inject_css(lang)

    # Language control (shell-level)
    render_language_toggle(lang)
    lang = get_lang()  # may have changed

    screen = st.session_state.screen
    if screen == Screen.SHARED_CONTEXT:
        render_shared_context(lang)
    elif screen == Screen.DISEASE:
        render_disease(lang)
    elif screen == Screen.WATERING:
        render_watering(lang)
    elif screen == Screen.NUTRIENT:
        render_nutrient(lang)
    elif screen == Screen.RESULTS:
        render_results(lang)
    else:
        st.session_state.screen = Screen.SHARED_CONTEXT
        st.rerun()


if __name__ == "__main__":
    main()
