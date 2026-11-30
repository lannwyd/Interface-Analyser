"""End-to-end tests running the full LangGraph pipeline on static images and demo HTML pages."""

from pathlib import Path
import pytest
from orchestrator import run_evaluation


def test_full_pipeline_on_synthetic_screenshot(synthetic_form_image):
    result = run_evaluation(image_path=str(synthetic_form_image))
    assert "validated_findings" in result
    assert isinstance(result["validated_findings"], list)
    assert len(result["validated_findings"]) >= 1
    for f in result["validated_findings"]:
        assert f.claim
        assert f.evidence
        assert f.severity
        assert f.recommendation
        assert f.confidence
        assert f.validation_status


def _chromium_available() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            b.close()
        return True
    except Exception:
        return False


@pytest.mark.skipif(not _chromium_available(), reason="Playwright Chromium binary not installed yet")
def test_demo_page_interaction(tmp_path):
    demo_html = Path("demo/registration_form.html").resolve()
    result = run_evaluation(
        url=f"file://{demo_html}",
        capture_dir=str(tmp_path / "captures"),
    )
    findings = result["validated_findings"]
    categories = {f.category for f in findings}
    assert "missing_lang" in categories
    assert "missing_label" in categories
    assert "broken_tab_order" in categories
    assert "small_target" in categories
    assert "missing_feedback" in categories
