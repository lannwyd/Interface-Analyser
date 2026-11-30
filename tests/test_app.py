"""Headless Streamlit UI tests using AppTest."""

from pathlib import Path
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_loads_without_exception():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    assert not at.exception
    assert len(at.title) == 1
    assert at.title[0].value == "Agentic Usability Evaluator"


def test_app_mode_switch_and_empty_input_guard():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.sidebar.button(key="run_eval_btn").click().run()
    assert not at.exception
    assert len(at.error) == 1
    assert "upload a screenshot" in at.error[0].value.lower()
