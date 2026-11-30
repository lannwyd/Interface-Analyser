"""Evaluation metrics from Workshop Section 5: Precision, Recall, F1, Kappa, Actionability, Reproducibility."""

import math
from statistics import mean, median
from sklearn.metrics import cohen_kappa_score
from vision.element_detector import compute_iou


def precision(true_positives: int, false_positives: int) -> float:
    total = true_positives + false_positives
    return true_positives / total if total > 0 else 0.0


def recall(true_positives: int, false_negatives: int) -> float:
    total = true_positives + false_negatives
    return true_positives / total if total > 0 else 0.0


def f1_score(p: float, r: float) -> float:
    return (2.0 * p * r / (p + r)) if (p + r) > 0 else 0.0


def inter_rater_kappa(rater1_labels: list[str], rater2_labels: list[str]) -> float:
    """Compute Cohen's kappa between two human reviewers across categorical issue labels."""
    if not rater1_labels or len(rater1_labels) != len(rater2_labels):
        raise ValueError("Both raters must provide equal-length non-empty label lists.")
    return float(cohen_kappa_score(rater1_labels, rater2_labels))


def _center_distance(a: dict[str, int], b: dict[str, int]) -> float:
    ax, ay = a["x"] + a["w"] / 2.0, a["y"] + a["h"] / 2.0
    bx, by = b["x"] + b["w"] / 2.0, b["y"] + b["h"] / 2.0
    return math.hypot(ax - bx, ay - by)


def findings_match(
    sys_finding: dict,
    gt_finding: dict,
    iou_threshold: float = 0.3,
    max_center_dist: float = 60.0,
) -> bool:
    """Matching rule (Slide 15): same underlying usability category AND same interface region."""
    sys_cat = (sys_finding.get("category") or "").strip().lower()
    raw_gt_cats = gt_finding.get("accepted_categories") or [gt_finding.get("category") or ""]
    gt_cats = {c.strip().lower() for c in raw_gt_cats if c and c.strip()}
    if not sys_cat or sys_cat not in gt_cats:
        return False

    sys_reg = sys_finding.get("evidence_region")
    gt_reg = gt_finding.get("evidence_region")
    if sys_reg is None or gt_reg is None:
        # Page-level / global findings match on category when either has no localized box.
        return True
    if compute_iou(sys_reg, gt_reg) >= iou_threshold:
        return True
    return _center_distance(sys_reg, gt_reg) <= max_center_dist


def evaluate_run(system_findings: list[dict], ground_truth_findings: list[dict]) -> dict:
    """Compute TP, FP, FN, Precision, Recall, and F1 using one-to-one greedy matching."""
    matched_gt: set[int] = set()
    matched_sys: set[int] = set()

    for si, sf in enumerate(system_findings):
        for gi, gf in enumerate(ground_truth_findings):
            if gi in matched_gt:
                continue
            if findings_match(sf, gf):
                matched_gt.add(gi)
                matched_sys.add(si)
                break

    tp = len(matched_sys)
    fp = len(system_findings) - tp
    fn = len(ground_truth_findings) - len(matched_gt)
    p = precision(tp, fp)
    r = recall(tp, fn)
    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f1_score(p, r), 4),
        "unmatched_system_ids": [
            system_findings[i].get("id") for i in range(len(system_findings)) if i not in matched_sys
        ],
        "missed_ground_truth_ids": [
            ground_truth_findings[j].get("id")
            for j in range(len(ground_truth_findings))
            if j not in matched_gt
        ],
    }


def summarize_actionability(ratings: list[float]) -> dict:
    """Summarize 1–5 human actionability rubric scores."""
    if not ratings:
        return {"count": 0, "mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0}
    return {
        "count": len(ratings),
        "mean": round(float(mean(ratings)), 2),
        "median": round(float(median(ratings)), 2),
        "min": float(min(ratings)),
        "max": float(max(ratings)),
    }


def measure_reproducibility(run_a_findings: list[dict], run_b_findings: list[dict]) -> dict:
    """Compare two repeat runs on the same input to quantify stable vs variable findings."""
    matched_b: set[int] = set()
    stable = 0
    for sf in run_a_findings:
        for bi, bf in enumerate(run_b_findings):
            if bi in matched_b:
                continue
            if findings_match(sf, bf):
                matched_b.add(bi)
                stable += 1
                break

    union_size = len(run_a_findings) + len(run_b_findings) - stable
    variable = union_size - stable
    rate = stable / union_size if union_size > 0 else 1.0
    return {
        "run_a_count": len(run_a_findings),
        "run_b_count": len(run_b_findings),
        "stable_findings": stable,
        "variable_findings": variable,
        "reproducibility_rate": round(rate, 4),
    }
