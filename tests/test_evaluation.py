"""Tests for Workshop Section 5 evaluation metrics and baseline comparator."""

import json
from evaluation.baseline import compare_agentic_vs_baseline
from evaluation.metrics import (
    evaluate_run,
    f1_score,
    findings_match,
    inter_rater_kappa,
    measure_reproducibility,
    precision,
    recall,
    summarize_actionability,
)


def test_precision_recall_f1():
    p = precision(4, 1)
    r = recall(4, 1)
    assert p == 0.8
    assert r == 0.8
    assert round(f1_score(p, r), 4) == 0.8


def test_matching_rule_and_evaluate_run():
    gt = [
        {"id": "GT-1", "category": "low_contrast", "evidence_region": {"x": 50, "y": 50, "w": 100, "h": 30}},
        {"id": "GT-2", "category": "missing_required_indicator", "evidence_region": None},
    ]
    sys_findings = [
        {"id": "ACC-1", "category": "low_contrast", "evidence_region": {"x": 55, "y": 52, "w": 95, "h": 30}},
        {"id": "HEU-1", "category": "missing_required_indicator", "evidence_region": None},
        {"id": "LAY-1", "category": "misalignment", "evidence_region": {"x": 10, "y": 10, "w": 40, "h": 20}},
    ]
    assert findings_match(sys_findings[0], gt[0])
    res = evaluate_run(sys_findings, gt)
    assert res["true_positives"] == 2
    assert res["false_positives"] == 1
    assert res["false_negatives"] == 0
    assert round(res["precision"], 2) == 0.67
    assert res["recall"] == 1.0


def test_kappa_actionability_reproducibility_and_baseline(tmp_path):
    kappa = inter_rater_kappa(["high", "medium", "low", "high"], ["high", "medium", "low", "medium"])
    assert 0.5 < kappa <= 1.0

    act = summarize_actionability([4, 5, 4, 3])
    assert act["mean"] == 4.0 and act["median"] == 4.0

    f_list = [{"id": "A-1", "category": "low_contrast", "evidence_region": None}]
    rep = measure_reproducibility(f_list, f_list)
    assert rep["reproducibility_rate"] == 1.0

    gt_path = tmp_path / "gt.json"
    ag_path = tmp_path / "ag.json"
    bl_path = tmp_path / "bl.json"
    gt_path.write_text(json.dumps({"findings": f_list}), encoding="utf-8")
    ag_path.write_text(json.dumps({"findings": f_list}), encoding="utf-8")
    bl_path.write_text(json.dumps({"findings": []}), encoding="utf-8")

    comp = compare_agentic_vs_baseline(ag_path, bl_path, gt_path)
    assert comp["agentic"]["f1"] == 1.0
    assert comp["single_vlm_baseline"]["f1"] == 0.0


def test_accepted_categories_matching():
    gt_composite = {
        "id": "G2-2",
        "category": "small_text",
        "accepted_categories": ["small_text", "low_contrast"],
        "evidence_region": {"x": 463, "y": 413, "w": 354, "h": 14},
    }
    sys_contrast = {
        "id": "INT-002",
        "category": "low_contrast",
        "evidence_region": {"x": 463, "y": 413, "w": 354, "h": 14},
    }
    assert findings_match(sys_contrast, gt_composite)
