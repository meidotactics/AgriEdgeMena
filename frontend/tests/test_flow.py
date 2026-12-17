from pathlib import Path
import sys

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "app.py"
ASSET = ROOT / "assets" / "leaf_sample.jpg"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from agri_edge import api


def _click(at, key):
    [b for b in at.button if b.key == key][0].click().run()


def _mock_watering_ok(*a, **k):
    return {"module":"watering","rule_version":"2.0.0","result":{"status_id":"WR10","status":"no_action","title":"No clear watering action needed now","reason":"r","caution":"","next_steps":[],"observed_evidence":[],"context_warnings":[],"missing_or_conflicting_fields":[],"validation_issues":[]}}


def _run_lang(lang, monkeypatch=None):
    if monkeypatch:
        monkeypatch.setattr(api, "assess_watering", _mock_watering_ok)
        def nutrient_response(answers):
            assert answers["C02"] == "hydroponic_soilless"
            assert answers["N14"] == "dry"
            return {"result": {"status_id": "NR01", "title": "Check observations",
                               "title_ar": "تحقق من الملاحظات", "next_step": "Check soil",
                               "next_step_ar": "تحقق من التربة"}}
        monkeypatch.setattr(api, "assess_nutrients", nutrient_response)
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception, at.exception
    if lang == "ar":
        at.session_state["lang"] = "ar"
        at.run()
    # context: next with nothing -> errors
    _click(at, "dock_ctx")
    assert at.session_state.page == "context"
    for k, v in {"w_C01": "tomato", "w_C02": "hydroponic", "w_C03": "flowering", "w_C04": "loamy"}.items():
        at.session_state[k] = v
    at.run()
    _click(at, "dock_ctx")
    assert at.session_state.page == "disease", at.session_state.page
    assert not at.exception
    # disease: skip (real prediction not required when skipping)
    _click(at, "dock_skip")
    assert at.session_state.page == "watering"
    assert not at.exception, at.exception
    ids = [w.key for w in at.radio] + [w.key for w in at.checkbox]
    assert "w_W07" not in ids, "W07 must be hidden for hydroponic"
    assert any(k.startswith("w_W15") for k in ids), "W15 visible"
    at.session_state["w_W04"] = "mild"
    at.run()
    assert "w_W05" in [w.key for w in at.radio]
    at.session_state["w_W05"] = "midday"
    at.session_state["w_W01"] = "dry"
    at.run()
    _click(at, "dock_next")
    assert at.session_state.page == "nutrient"
    assert not at.exception, at.exception
    keys = [w.key for w in at.radio] + [w.key for w in at.selectbox]
    assert "w_N16" in keys and "w_N14" in keys
    at.session_state["w_N01"] = "no"
    at.run()
    keys = [w.key for w in at.radio] + [w.key for w in at.selectbox]
    assert "w_N16" not in keys and "w_N02" not in keys, "N16 and N02-08 hidden when N01=No"
    at.session_state["w_N01"] = "yes"
    at.run()
    _click(at, "dock_next")
    assert at.session_state.page == "review"
    _click(at, "dock_submit")
    assert at.session_state.page == "results", at.session_state.page
    assert not at.exception, at.exception
    html = " ".join(m.proto.body for m in at.get("html"))
    assert "NR01" not in html
    assert "Check observations" in html or "تحقق من الملاحظات" in html


def test_flow_en(monkeypatch):
    _run_lang("en", monkeypatch)


def test_flow_ar(monkeypatch):
    _run_lang("ar", monkeypatch)


def test_photo_state():
    """Disease page with a staged photo shows filename/size, staged chip and message."""
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    at.session_state["page"] = "disease"
    at.session_state["answers"] = {"C01": "tomato"}
    at.session_state["photo"] = ASSET.read_bytes()
    at.session_state["photo_meta"] = {"name": "tomato_leaf_sample.jpg", "size": 1887437}
    at.run()
    assert not at.exception, at.exception
    html = " ".join(m.value for m in at.markdown)
    assert "tomato_leaf_sample.jpg" in html and "1.8 MB" in html and "stepper" in html
