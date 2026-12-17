# Agri-Edge MENA — Streamlit frontend

Mobile-first (390–448 px column) tomato-crop assessment wizard, converted from the
`Agri-Edge MENA.figcraft` Figma file. English LTR + Arabic RTL, all 5 steps of the design:

`Shared Context (C01–C04)` → `Disease Classification` → `Watering Assessment (W01–W15)` →
`Nutrient Screening (N01–N19)` → `Final Submission` → `Results`

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Structure

```
app.py                     entry point + router
.streamlit/config.toml     theme (primary #153328, bg #F7FAF4)
assets/                    leaf photo + Grad-CAM overlay extracted from the .fig
agri_edge/
  theme.py                 design tokens + CSS (colors, type scale, 48px targets, RTL, sticky dock)
  questions.py             questionnaire schema — every question/option, EN + AR, single source of truth
  i18n.py                  UI strings (EN/AR)
  components.py            app bar, stepper, question renderer, Back/Skip/Next dock
  state.py                 session state + navigation
  rules.py                 MOCK backend: V4 rule engine + the 10 result preview states
  pages/                   context, disease, watering, nutrient, review, results
```

## Behaviour implemented from the design

- Answers persist in `st.session_state.answers`; nothing leaves the device until "Submit Assessment".
- Conditional logic: W05 (when wilting) only if W04 is mild/severe; W07 (rain) hidden for hydroponic;
  N02–N08 hidden when N01 = No; N05 (vein colour) revealed when N03 includes Yellow;
  N14/N15 prefilled from W01/W03; "None / Not sure" options in multi-selects clear other choices.
- Validation: shared-context dropdowns required; N11 "No" + a lesion option blocks Next.
- Skip marks a module as skipped; skipped modules show as excluded on the review and results screens.
- Results page has the QA "Preview Result State (Mock)" switcher with all 10 states.

## Tests

```bash
pip install -r requirements-dev.txt
./.venv/bin/python -m pytest -q    # from project root
```

## Things to know

- **Backend is mocked** (`rules.py`, results labelled "MOCK BACKEND DATA" as in the design). Replace
  `rules.evaluate()` with your API call. Disease result ("Late Blight") is static mock data.
- **Arabic copy**: taken from the Figma Arabic canvas wherever it exists (disease subtitle/helper/staged texts now included). English equivalents the EN frames lack are marked `[EN-DRAFT]` in `i18n.py`; one Arabic typo in Figma (W14 "نقاط" → "قطّارة") was corrected. Strings the file did not contain
  (results screen, N05/N17/N19, a few helper texts) are my drafts — marked `[AR-DRAFT]` / `AR-DRAFT`
  in `i18n.py` and `questions.py`; please have a native speaker review them.
- The design has no language toggle; a compact EN / العربية switch was added at the top.
- Fonts (Plus Jakarta Sans, Inter, JetBrains Mono, IBM Plex Sans Arabic) load from Google Fonts; icons are inline SVG.
- Visual guides (symptom / yellowing patterns) were vector illustrations in Figma; they are text descriptions here —
  drop exported images into `assets/` and render them in `pages/nutrient.py::_guide`.
- Requires Streamlit ≥ 1.50 (`st.container(key=…)`, `st.segmented_control`, `width="stretch"`).

## Design-fidelity pass (v0.2) — see CHANGES.md
