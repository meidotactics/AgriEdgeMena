from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agri_edge import api

APP = ROOT / "app.py"


def test_map_watering_values_to_backend_codes():
    assert api.map_watering_value("C02", "greenhouse") == "soil_greenhouse"
    assert api.map_watering_value("W01", "saturated") == "very_wet_saturated"
    assert api.map_watering_value("W06", "24h") == "within_24_hours"
    assert api.map_watering_value("W15", ["rapid", "none"]) == ["rapid_decline", "none_observed"]


def test_build_watering_answers_maps_and_drops_inactive_conditionals():
    frontend = {
        "C01": "tomato", "C02": "hydroponic", "C03": "vegetative", "C04": "loamy",
        "W01": "dry", "W02": "below", "W03": "normal", "W04": "no",
        "W05": "midday",  # inactive because W04=no
        "W06": "24h", "W07": "light",  # inactive because hydroponic
        "W08": "drip", "W15": ["rapid", "several"],
    }
    out = api.build_watering_answers(frontend)
    assert out["C02"] == "hydroponic_soilless"
    assert out["W01"] == "dry"
    assert out["W02"] == "below_surface_near_roots"
    assert "W05" not in out
    assert "W07" not in out
    assert out["W15"] == ["rapid_decline", "nearby_plants_affected"]


def test_w07_visibility_matches_backend_contract():
    # Active only for open_field/container.
    for c02 in ("open_field", "container"):
        assert api.is_watering_question_active("W07", {"C02": c02}) is True
    for c02 in ("greenhouse", "hydroponic", "unsure", None, ""):
        assert api.is_watering_question_active("W07", {"C02": c02}) is False


def test_w14_visibility_matches_backend_contract():
    # Active only when W01 dry AND W06 recent (24h/1_2d).
    assert api.is_watering_question_active("W14", {"W01": "dry", "W06": "24h"}) is True
    assert api.is_watering_question_active("W14", {"W01": "dry", "W06": "1_2d"}) is True
    # W01 not dry
    for w01 in ("saturated", "slight", "adequate", "unknown", None):
        assert api.is_watering_question_active("W14", {"W01": w01, "W06": "24h"}) is False
    # W06 not recent
    for w06 in ("3_4d", "5d_plus", "unsure", None):
        assert api.is_watering_question_active("W14", {"W01": "dry", "W06": w06}) is False
    # unknown/unset
    assert api.is_watering_question_active("W14", {}) is False
    assert api.is_watering_question_active("W14", {"W01": "dry"}) is False
    assert api.is_watering_question_active("W14", {"W06": "24h"}) is False


def test_build_watering_answers_keeps_active_conditionals():
    frontend = {
        "C01": "tomato", "C02": "open_field", "W01": "dry", "W02": "below", "W03": "normal",
        "W04": "mild", "W05": "midday", "W06": "24h", "W07": "none", "W14": "none",
    }
    out = api.build_watering_answers(frontend)
    assert out["W05"] == "midday_recovers"
    assert out["W07"] == "none"
    assert out["W14"] == "no_obvious_issue"


def test_stale_w07_not_submitted_when_c02_becomes_ineligible():
    # W07 was previously answered for open_field, then user changed C02 to greenhouse.
    frontend = {
        "C01": "tomato", "C02": "greenhouse", "W01": "dry", "W02": "below", "W03": "normal",
        "W04": "no", "W06": "24h", "W07": "light", "W08": "drip",
    }
    out = api.build_watering_answers(frontend)
    assert "W07" not in out
    # other active answers remain intact/mapped
    assert out["C02"] == "soil_greenhouse"
    assert out["W01"] == "dry"
    assert out["W08"] == "drip"


def test_stale_w14_not_submitted_when_conditions_become_ineligible():
    base = {
        "C01": "tomato", "C02": "open_field", "W01": "dry", "W02": "below", "W03": "normal",
        "W04": "no", "W06": "24h", "W07": "none", "W14": "blocked", "W08": "drip",
    }
    # W01 becomes not dry
    a = dict(base, W01="adequate")
    out = api.build_watering_answers(a)
    assert "W14" not in out
    assert out["W01"] == "adequately_moist"
    # W06 becomes not recent
    b = dict(base, W06="3_4d")
    out = api.build_watering_answers(b)
    assert "W14" not in out
    assert out["W06"] == "three_to_four_days"
    # unknown/unset
    c = dict(base); c.pop("W06")
    out = api.build_watering_answers(c)
    assert "W14" not in out
    d = dict(base); d.pop("W01")
    out = api.build_watering_answers(d)
    assert "W14" not in out


def test_get_watering_questions_success(monkeypatch):
    payload = {"module": "watering", "questions": [{"code": "C01"}], "conditional_visibility": {}}

    class Resp:
        status_code = 200
        def json(self):
            return payload

    monkeypatch.setattr(api.requests, "get", lambda *a, **k: Resp())
    assert api.get_watering_questions()["questions"][0]["code"] == "C01"


def test_assess_watering_posts_json_and_parses_wrapped_response(monkeypatch):
    captured = {}

    class Resp:
        status_code = 200
        def json(self):
            return {"module": "watering", "result": {"status_id": "WR05", "status": "needs_water", "title": "t", "reason": "r", "caution": "c", "next_steps": [], "observed_evidence": [], "context_warnings": [], "missing_or_conflicting_fields": []}}

    def fake_post(url, json=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return Resp()

    monkeypatch.setattr(api.requests, "post", fake_post)
    body = api.assess_watering({"C01": "tomato"}, strict=False, timeout=9)
    assert captured["url"].endswith("/assessments/watering")
    assert captured["json"] == {"answers": {"C01": "tomato"}, "strict": False}
    assert body["result"]["status_id"] == "WR05"


def test_assess_watering_http_422(monkeypatch):
    class Resp:
        status_code = 422
        text = "bad"
        def json(self):
            return {"detail": {"message": "Some answers are invalid or contradictory.", "issues": [{"field": "W01", "code": "INVALID_VALUE", "message": "bad"}]}}
    monkeypatch.setattr(api.requests, "post", lambda *a, **k: Resp())
    try:
        api.assess_watering({"W01": "banana"}, strict=True)
    except RuntimeError as e:
        assert "W01" in str(e)
    else:
        raise AssertionError("expected error")


def test_assess_watering_http_503_malformed(monkeypatch):
    class Resp:
        status_code = 503
        text = "kb down"
        def json(self):
            return {"detail": "Watering knowledge base is unavailable or invalid."}
    monkeypatch.setattr(api.requests, "post", lambda *a, **k: Resp())
    try:
        api.assess_watering({"C01": "tomato"})
    except RuntimeError as e:
        assert "unavailable" in str(e).lower()
    else:
        raise AssertionError("expected error")

    class BadResp:
        status_code = 200
        def json(self):
            return {"module": "watering"}
    monkeypatch.setattr(api.requests, "post", lambda *a, **k: BadResp())
    try:
        api.assess_watering({"C01": "tomato"})
    except RuntimeError as e:
        assert "missing result" in str(e).lower() or "malformed" in str(e).lower()
    else:
        raise AssertionError("expected error")


def test_review_submits_real_watering_and_shows_result(monkeypatch):
    captured = {}

    def fake_assess(answers, strict=False, timeout=30.0):
        captured["answers"] = answers
        captured["strict"] = strict
        return {
            "module": "watering", "rule_version": "2.0.0",
            "result": {
                "status_id": "WR05", "status": "needs_water",
                "title": "Likely needs water now",
                "reason": "Root zone is dry.",
                "caution": "Check soil.",
                "next_steps": [{"id": "s1", "text": "Water now."}],
                "observed_evidence": [{"field": "W01", "value": "dry", "text": "Root-zone moisture: Dry"}],
                "context_warnings": [], "missing_or_conflicting_fields": [], "validation_issues": []
            }
        }

    monkeypatch.setattr(api, "assess_watering", fake_assess)

    at = AppTest.from_file(str(APP), default_timeout=30).run()
    for k, v in {"w_C01": "tomato", "w_C02": "open_field", "w_C03": "vegetative", "w_C04": "loamy"}.items():
        at.session_state[k] = v
    at.run()
    # go context -> disease (skip) -> watering -> nutrient (skip) -> review
    for key in ["dock_ctx"]:
        [b for b in at.button if b.key == key][0].click().run()
    [b for b in at.button if b.key == "dock_skip"][0].click().run()  # disease
    # set watering answers
    for k, v in {"w_W01": "dry", "w_W02": "below", "w_W03": "normal", "w_W04": "no"}.items():
        at.session_state[k] = v
    at.run()
    [b for b in at.button if b.key == "dock_next"][0].click().run()  # to nutrient
    [b for b in at.button if b.key == "dock_skip"][0].click().run()  # skip nutrient
    assert at.session_state.page == "review"
    [b for b in at.button if b.key == "dock_submit"][0].click().run()
    assert at.session_state.page == "results"
    assert at.session_state.watering_result["result"]["status_id"] == "WR05"
    assert captured["answers"]["W01"] == "dry"
    assert captured["answers"]["W02"] == "below_surface_near_roots"
    assert captured["strict"] is False
    html = " ".join(m.proto.body for m in at.get("html"))
    assert "WR05" not in html
    assert "Your plant may need water" in html


def test_review_watering_api_failure_shows_error_no_fake_result(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("HTTP 503")
    monkeypatch.setattr(api, "assess_watering", boom)

    at = AppTest.from_file(str(APP), default_timeout=30).run()
    for k, v in {"w_C01": "tomato", "w_C02": "open_field", "w_C03": "vegetative", "w_C04": "loamy"}.items():
        at.session_state[k] = v
    at.run()
    [b for b in at.button if b.key == "dock_ctx"][0].click().run()
    [b for b in at.button if b.key == "dock_skip"][0].click().run()
    for k, v in {"w_W01": "dry", "w_W02": "below", "w_W03": "normal", "w_W04": "no"}.items():
        at.session_state[k] = v
    at.run()
    [b for b in at.button if b.key == "dock_next"][0].click().run()
    [b for b in at.button if b.key == "dock_skip"][0].click().run()
    [b for b in at.button if b.key == "dock_submit"][0].click().run()
    assert at.session_state.page == "review"
    assert at.session_state.watering_result is None
    assert at.session_state.watering_error


def _goto_watering(at):
    # context filled
    for k, v in {"w_C01": "tomato", "w_C02": "open_field", "w_C03": "vegetative", "w_C04": "loamy"}.items():
        at.session_state[k] = v
    at.run()
    [b for b in at.button if b.key == "dock_ctx"][0].click().run()
    [b for b in at.button if b.key == "dock_skip"][0].click().run()  # skip disease
    assert at.session_state.page == "watering"
    return at


def test_ui_w07_visibility_and_stale_answer_not_submitted(monkeypatch):
    captured = {}
    def fake_assess(answers, strict=False, timeout=30.0):
        captured["answers"] = answers
        return {"module":"watering","rule_version":"2.0.0","result":{"status_id":"WR10","status":"no_action","title":"t","reason":"r","caution":"","next_steps":[],"observed_evidence":[],"context_warnings":[],"missing_or_conflicting_fields":[],"validation_issues":[]}}
    monkeypatch.setattr(api, "assess_watering", fake_assess)

    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at = _goto_watering(at)

    # open_field => W07 visible
    ids = {w.key for w in at.radio}
    assert "w_W07" in ids

    # answer W07 then switch to greenhouse => W07 hidden and cleared
    at.session_state["w_W07"] = "light"
    at.session_state.answers["C02"] = "greenhouse"
    at.run()
    ids = {w.key for w in at.radio}
    assert "w_W07" not in ids
    assert "W07" not in at.session_state.answers

    # switch to container => visible; hydroponic => hidden
    at.session_state.answers["C02"] = "container"
    at.run()
    assert "w_W07" in {w.key for w in at.radio}
    at.session_state.answers["C02"] = "hydroponic"
    at.run()
    assert "w_W07" not in {w.key for w in at.radio}

    # submit from greenhouse with stale W07 previously set; ensure not submitted
    at.session_state.answers["C02"] = "greenhouse"
    at.session_state["w_W01"] = "dry"
    at.session_state["w_W02"] = "below"
    at.session_state["w_W03"] = "normal"
    at.session_state["w_W04"] = "no"
    at.session_state["w_W06"] = "24h"
    at.session_state["w_W07"] = "light"  # stale/manual injection
    at.session_state["answers"]["W07"] = "light"
    at.run()
    [b for b in at.button if b.key == "dock_next"][0].click().run()  # to nutrient
    [b for b in at.button if b.key == "dock_skip"][0].click().run()  # skip nutrient
    [b for b in at.button if b.key == "dock_submit"][0].click().run()
    assert "W07" not in captured["answers"]


def test_ui_w14_visibility_and_stale_answer_not_submitted(monkeypatch):
    captured = {}
    def fake_assess(answers, strict=False, timeout=30.0):
        captured["answers"] = answers
        return {"module":"watering","rule_version":"2.0.0","result":{"status_id":"WR05","status":"needs_water","title":"t","reason":"r","caution":"","next_steps":[],"observed_evidence":[],"context_warnings":[],"missing_or_conflicting_fields":[],"validation_issues":[]}}
    monkeypatch.setattr(api, "assess_watering", fake_assess)

    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at = _goto_watering(at)

    # not visible by default
    assert "w_W14" not in {w.key for w in at.radio}

    # visible when dry + 24h
    at.session_state["w_W01"] = "dry"
    at.session_state["w_W06"] = "24h"
    at.run()
    assert "w_W14" in {w.key for w in at.radio}

    # visible when dry + 1_2d
    at.session_state["w_W06"] = "1_2d"
    at.run()
    assert "w_W14" in {w.key for w in at.radio}

    # hidden when W01 not dry
    at.session_state["w_W01"] = "adequate"
    at.session_state["w_W06"] = "24h"
    at.run()
    assert "w_W14" not in {w.key for w in at.radio}

    # hidden when W06 3_4d / 5d_plus / unknown
    at.session_state["w_W01"] = "dry"
    for w06 in ("3_4d", "5d_plus", "unsure"):
        at.session_state["w_W06"] = w06
        at.run()
        assert "w_W14" not in {w.key for w in at.radio}

    # hidden when unset
    at.session_state["answers"].pop("W01", None)
    at.session_state["answers"].pop("W06", None)
    at.run()
    assert "w_W14" not in {w.key for w in at.radio}

    # stale W14 must not be submitted when condition becomes ineligible
    at.session_state["w_C02"] = "open_field"
    at.session_state["w_W01"] = "dry"
    at.session_state["w_W02"] = "below"
    at.session_state["w_W03"] = "normal"
    at.session_state["w_W04"] = "no"
    at.session_state["w_W06"] = "3_4d"  # ineligible
    at.session_state["w_W14"] = "blocked"  # stale/manual injection
    at.session_state["answers"]["W14"] = "blocked"
    at.run()
    [b for b in at.button if b.key == "dock_next"][0].click().run()
    [b for b in at.button if b.key == "dock_skip"][0].click().run()
    [b for b in at.button if b.key == "dock_submit"][0].click().run()
    assert "W14" not in captured["answers"]
    assert captured["answers"]["W01"] == "dry"
    assert captured["answers"]["W06"] == "three_to_four_days"
