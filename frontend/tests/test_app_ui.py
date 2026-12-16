from __future__ import annotations

from streamlit.testing.v1 import AppTest


def test_app_boots_and_renders_shared_context():
    at = AppTest.from_file("app.py")
    at.run(timeout=30)
    assert not at.exception
    # shared context title present
    assert any("Common Questions" in m.value for m in at.markdown)
    # radio widgets exist (C01/C04)
    assert len(at.radio) >= 2


def test_language_toggle_switches_to_arabic_rtl():
    at = AppTest.from_file("app.py")
    at.run(timeout=30)
    assert not at.exception
    # first radio is language toggle
    at.radio[0].set_value("ar").run(timeout=30)
    assert not at.exception
    # Arabic title appears
    assert any("الأسئلة المشتركة" in m.value for m in at.markdown)
    # RTL direction injected
    assert any("direction: rtl" in m.value for m in at.markdown)


def test_navigation_to_disease_screen_is_ui_only_placeholder():
    at = AppTest.from_file("app.py")
    at.run(timeout=30)
    assert not at.exception
    # move to disease (Next on shared context)
    at.button(key="next_shared_context").click().run(timeout=30)
    assert not at.exception
    # disease title + not integrated notice
    assert any("Disease Classification" in m.value for m in at.markdown)
    assert any("not yet integrated" in m.value.lower() for m in at.markdown)
    # no text inputs (no free text)
    assert len(at.text_input) == 0
    assert len(at.text_area) == 0


def test_navigation_reaches_results_shell():
    at = AppTest.from_file("app.py")
    at.run(timeout=30)
    # shared -> disease
    at.button(key="next_shared_context").click().run(timeout=30)
    # disease -> watering
    at.button(key="next_disease").click().run(timeout=30)
    # watering -> nutrient
    at.button(key="next_watering").click().run(timeout=30)
    # nutrient -> results
    at.button(key="next_nutrient").click().run(timeout=30)
    assert not at.exception
    assert any("Results" in m.value for m in at.markdown)
    assert any("Not integrated yet" in m.value for m in at.markdown)
