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


@pytest.mark.skipif(not _chromium_available(), reason="Playwright Chromium binary not installed yet")
def test_dom_checks_for_errors_buttons_dots_and_heading_hierarchy(tmp_path):
    html_file = tmp_path / "clean_with_targeted_defects.html"
    html_file.write_text(
        """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Test</title>
<style>
  h1 { font-size: 15px; }
  h2 { font-size: 30px; }
  .err { color: #fca5a5; background: #fff; }
  .btn { background: #e5e7eb; color: #111827; padding: 12px 24px; border: 0; border-radius: 6px; min-height: 44px; }
  .dot { display: inline-block; width: 12px; height: 12px; border-radius: 50%; }
  .g { background: #16a34a; } .r { background: #dc2626; }
</style></head>
<body>
  <h1>Small page title</h1>
  <h2>Huge section title</h2>
  <p>Fields marked * are required.</p>
  <div class="field"><label for="em">Email *</label><input id="em" value="bad"><div class="err">Invalid email</div></div>
  <table><tr><td>A</td><td><span class="dot g"></span></td></tr><tr><td>B</td><td><span class="dot r"></span></td></tr></table>
  <button class="btn">Send message</button>
  <button class="btn">Reset form</button>
</body></html>""",
        encoding="utf-8",
    )
    result = run_evaluation(
        url=f"file://{html_file.resolve()}",
        capture_dir=str(tmp_path / "captures"),
    )
    cats = {f.category for f in result["validated_findings"]}
    assert "low_contrast" in cats
    assert "destructive_button_unmarked" in cats
    assert "color_only_indicator" in cats
    assert "weak_hierarchy" in cats
    assert "missing_label" not in cats
    assert "missing_required_indicator" not in cats
