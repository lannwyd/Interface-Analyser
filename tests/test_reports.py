"""Tests for JSON, HTML, Markdown, and unified bundle exporters."""

import json
from reports.exporter import save_all_reports
from reports.html_report import generate_html_report
from reports.json_report import generate_json_report
from reports.markdown_report import generate_markdown_report


def test_all_report_formats(synthetic_form_image, sample_finding, tmp_path):
    validated = sample_finding.model_copy(update={"validation_status": "validated"})
    state = {
        "image_path": str(synthetic_form_image),
        "image_width": 600,
        "image_height": 480,
        "url": None,
        "elements": [],
        "ocr_texts": [],
        "layout_findings": [],
        "grid_info": None,
        "accessibility_findings": [],
        "heuristic_findings": [],
        "interaction_findings": [],
        "dom_data": None,
        "recommendations": [validated],
        "validated_findings": [validated],
        "errors": [],
        "warnings": ["No URL provided"],
    }

    report_dict = generate_json_report(state, run_id="test-run")
    assert report_dict["metadata"]["severity_summary"]["high"] == 1
    assert report_dict["findings"][0]["severity"] == "high"

    html = generate_html_report(state, run_id="test-run")
    assert "USABILITY EVALUATION REPORT" in html
    assert validated.claim in html

    md = generate_markdown_report(state, run_id="test-run")
    assert "## Findings" in md

    saved = save_all_reports(state, output_dir=tmp_path, run_id="test-run")
    assert saved["json"].exists()
    assert saved["html"].exists()
    assert saved["markdown"].exists()
    assert saved["annotated"].exists()
    parsed = json.loads(saved["json"].read_text(encoding="utf-8"))
    assert parsed["metadata"]["total_findings"] == 1
