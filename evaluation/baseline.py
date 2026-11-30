"""Zero-API-cost comparison between the deterministic agentic pipeline and a single-VLM baseline."""

import json
from pathlib import Path
from evaluation.metrics import evaluate_run, measure_reproducibility


def load_findings_json(json_path: str | Path) -> list[dict]:
    """Load findings list from either a full report.json or a raw ground-truth/baseline list."""
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    if isinstance(data, dict) and "findings" in data:
        return data["findings"]
    if isinstance(data, list):
        return data
    raise ValueError(f"Expected dict with 'findings' or list in {json_path}")


def compare_agentic_vs_baseline(
    agentic_report_path: str | Path,
    baseline_report_path: str | Path,
    ground_truth_path: str | Path,
    agentic_repeat_path: str | Path | None = None,
    baseline_repeat_path: str | Path | None = None,
) -> dict:
    """Compute side-by-side Precision, Recall, F1, and optional Reproducibility vs ground truth."""
    gt = load_findings_json(ground_truth_path)
    agentic = load_findings_json(agentic_report_path)
    baseline = load_findings_json(baseline_report_path)

    comparison = {
        "agentic": evaluate_run(agentic, gt),
        "single_vlm_baseline": evaluate_run(baseline, gt),
    }
    if agentic_repeat_path:
        comparison["agentic"]["reproducibility"] = measure_reproducibility(
            agentic, load_findings_json(agentic_repeat_path)
        )
    if baseline_repeat_path:
        comparison["single_vlm_baseline"]["reproducibility"] = measure_reproducibility(
            baseline, load_findings_json(baseline_repeat_path)
        )
    return comparison
