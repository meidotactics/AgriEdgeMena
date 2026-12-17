# agri-edge-mena_update — Tech Info

## What this folder is
`agri-edge-mena_update/` is a **separate Streamlit frontend prototype** for Agri-Edge MENA (tomato crop assessment wizard). It is a self-contained mini-project with its own `.git` repository, virtualenv (`.venv/`), tests, and design source.

It appears to be a UI/design-update prototype (mobile-first wizard) that is **not wired to the main backend API** in this workspace; decision logic is mocked locally.

## Tech stack
- **Language:** Python
- **UI framework:** Streamlit (`streamlit==1.68.0`, per `requirements.txt`)
- **Dev/test:** `pytest` (`requirements-dev.txt`), tests under `tests/`
- **Config:** `.streamlit/config.toml` (theme: primary `#153328`, background `#F7FAF4`)
- **Assets:** static images in `assets/` (`leaf_sample.jpg`, `gradcam_overlay.png`)
- **Design source:** `Agri-Edge MENA.figcraft` (Figma/Figcraft export used for UI conversion)
- **Fonts/icons:** Google Fonts + inline SVG icons (per README)

## Run / test
```bash
pip install -r requirements.txt
streamlit run app.py
```

Tests:
```bash
pip install -r requirements-dev.txt
./.venv/bin/python -m pytest -q
```

## Project structure
```text
agri-edge-mena_update/
  app.py                  # Streamlit entry point + route dispatch
  agri_edge/
    __init__.py
    components.py         # app bar, stepper, question renderer, nav dock, helpers
    i18n.py               # EN/AR UI strings
    icons.py              # inline SVG icons
    questions.py          # questionnaire schema (C01-C04, W01-W15, N01-N19), single source of truth
    rules.py              # MOCK backend/rule evaluation + 10 result preview scenarios
    state.py              # session state, language/RTL helpers, navigation
    theme.py              # design tokens + injected CSS
    pages/
      __init__.py
      context.py          # shared context (C01-C04)
      disease.py          # disease photo/classification step
      watering.py         # watering assessment (W01-W15)
      nutrient.py         # nutrient screening (N01-N19)
      review.py           # final submission/review
      results.py          # results summary + mock scenario preview
  assets/                 # leaf photo + Grad-CAM overlay
  tests/                  # app/rule/component tests
  .streamlit/config.toml  # Streamlit theme
  README.md               # usage/behavior notes
  CHANGES.md              # design-fidelity pass notes
  Agri-Edge MENA.figcraft # design file
```

## Application flow (wizard)
Routes/pages (from `app.py` / `state.py`):
1. `context` — Shared context (`C01`-`C04`)
2. `disease` — Disease classification (leaf photo)
3. `watering` — Watering assessment (`W01`-`W15`)
4. `nutrient` — Nutrient screening (`N01`-`N19`)
5. `review` — Final submission (only completed modules included)
6. `results` — Unified results summary

Navigation is managed via `st.session_state.page` (`state.go()` / `state.reset()`).

## Key implementation details
- **Session state (`agri_edge/state.py`):** stores `page`, `lang`, `answers`, staged `photo`/`photo_meta`, `skipped` modules, validation `errors`, and QA `scenario`.
- **Bilingual UI:** English/Arabic support (`lang` = `en`/`ar`, RTL helper). `i18n.py` contains UI strings; `questions.py` contains bilingual question/option labels. README notes some draft/translated strings need review.
- **Question schema (`questions.py`):** single source of truth for questionnaire IDs/options; supports radio/multi/select and exclusive multi-select options (e.g. `None` / `Not sure`).
- **Conditional/validation behavior (per README/CHANGES):**
  - W05 shown only when W04 is mild/severe
  - W07 hidden for hydroponic context
  - N02-N08 hidden when N01 = No (and cleared)
  - N05 shown when N03 includes Yellow
  - N14/N15 prefilled from W01/W03
  - Multi-select "None / Not sure" clears other choices
  - N11 conflict validation (`No` cannot combine with lesion option)
  - Skip marks module as excluded from review/results
- **Mock backend (`agri_edge/rules.py`):** `evaluate()` returns V4-style module results (`status_id`, `rule_id`, evidence, warnings, missing fields, next steps) and supports 10 preview scenarios (all completed, skipped modules, insufficient/conflict/unsupported/mixed/excess/no-signs). Disease result is static mock data.
- **Results UI (`pages/results.py`):** shows mock-backend badge, summary chips, disease/watering/nutrient cards, photo + Grad-CAM display, evidence/next-steps expanders, submitted answers JSON, disclaimer, and "Start New Assessment".
- **Design-fidelity notes (`CHANGES.md`):** documents alignment fixes vs Figma (stepper/dock/cards/typography/colors), bug fixes (stale widget state, conditional reveal lag), and known gaps (some visual-guide illustrations still text, some Figma inconsistencies).

## Relation to main workspace project
- The main workspace also has a `frontend/` Streamlit app and a real FastAPI backend (`backend/main.py`) with `/predict` and `/assessments/watering`.
- This `agri-edge-mena_update/` folder is a **separate UI prototype** with its own local mock rules (`agri_edge/rules.py`) and no direct API client wiring to `backend/main.py`.
- It contains generated/runtime artifacts (`.venv/`, `__pycache__/`, `.pytest_cache/`, `.git/`) that are not source code.

## Notable files for handoff
- `app.py` — entry/router
- `agri_edge/questions.py` — questionnaire contract (IDs/options)
- `agri_edge/rules.py` — mock decision logic (replace `evaluate()` with real API integration)
- `agri_edge/components.py` — reusable UI/widgets and answer-state handling
- `agri_edge/state.py` — session/navigation model
- `README.md` / `CHANGES.md` — product/design behavior and known issues
