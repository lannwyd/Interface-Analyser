"""Layout Analysis Agent: evaluates alignment, spacing, grouping, and visual hierarchy."""

from checks.alignment import AlignmentChecker
from checks.grouping import GroupingChecker
from config import Confidence, Config, Severity
from models.element import ElementType
from models.finding import Finding
from state import EvaluationState


def layout_agent(state: EvaluationState) -> dict:
    """Analyze layout quality across perceived UI elements."""
    cfg = Config()
    elements = state.get("elements", [])
    findings: list[Finding] = []

    findings.extend(AlignmentChecker(cfg).check_left_alignment(elements))
    findings.extend(GroupingChecker().check_visual_grouping(elements))

    headings = [e for e in elements if e.element_type == ElementType.HEADING]
    labels = [e for e in elements if e.element_type == ElementType.LABEL]
    if labels and not headings and len(labels) >= 4:
        findings.append(
            Finding(
                id="LAY-HIERARCHY",
                claim="Possible issue: No clear visual heading hierarchy detected above labels",
                evidence=f"Found {len(labels)} text labels with uniform text height and 0 prominent headings.",
                severity=Severity.LOW,
                recommendation="Establish clear typographic hierarchy (larger/bolder page title and section headings).",
                confidence=Confidence.POSSIBLE,
                category="weak_hierarchy",
                agent_source="layout",
            )
        )

    grid_info = {
        "left_margins": sorted(
            {round(e.bbox["x"], -1) for e in elements if e.element_type != ElementType.CONTAINER}
        )
    }
    return {"layout_findings": findings, "grid_info": grid_info}
