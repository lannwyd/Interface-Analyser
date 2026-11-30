"""Recommendation Agent: aggregates, deduplicates, prioritizes, and numbers findings."""

from config import Confidence, Severity
from models.finding import Finding
from state import EvaluationState
from vision.element_detector import compute_iou

SEVERITY_RANK = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2}
CONFIDENCE_RANK = {Confidence.VERIFIED: 0, Confidence.PROBABLE: 1, Confidence.POSSIBLE: 2}
SOURCE_RANK = {"interaction": 0, "accessibility": 1, "heuristic": 2, "layout": 3}


def _deduplicate_findings(findings: list[Finding]) -> list[Finding]:
    """Merge duplicate findings sharing category and overlapping region (or global category)."""
    sorted_input = sorted(
        findings,
        key=lambda f: (
            CONFIDENCE_RANK.get(f.confidence, 9),
            SOURCE_RANK.get(f.agent_source, 9),
            SEVERITY_RANK.get(f.severity, 9),
        ),
    )
    kept: list[Finding] = []
    for cand in sorted_input:
        duplicate = False
        for prev in kept:
            if prev.category != cand.category:
                continue
            if prev.evidence_region is None and cand.evidence_region is None:
                duplicate = True
                break
            if prev.evidence_region and cand.evidence_region:
                if compute_iou(prev.evidence_region, cand.evidence_region) >= 0.4:
                    duplicate = True
                    break
            elif prev.confidence == Confidence.VERIFIED and cand.confidence == Confidence.POSSIBLE:
                duplicate = True
                break
        if not duplicate:
            kept.append(cand.model_copy())
    return kept


def recommendation_agent(state: EvaluationState) -> dict:
    """Aggregate findings from all specialist agents, deduplicate, sort by severity, and re-number."""
    all_findings = (
        state.get("layout_findings", [])
        + state.get("accessibility_findings", [])
        + state.get("heuristic_findings", [])
        + state.get("interaction_findings", [])
    )

    unique = _deduplicate_findings(all_findings)
    unique.sort(key=lambda f: (SEVERITY_RANK.get(f.severity, 9), CONFIDENCE_RANK.get(f.confidence, 9)))

    for idx, f in enumerate(unique, start=1):
        prefix = f.agent_source[:3].upper()
        f.id = f"{prefix}-{idx:03d}"

    return {"recommendations": unique}
