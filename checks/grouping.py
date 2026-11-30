"""Proximity-based visual grouping and flat-form sectioning checks."""

from config import Confidence, Severity
from models.element import ElementType, UIElement
from models.finding import Finding


class GroupingChecker:
    """Detects erratic vertical spacing and ungrouped dense form layouts."""

    def check_visual_grouping(self, elements: list[UIElement]) -> list[Finding]:
        findings: list[Finding] = []
        content = [e for e in elements if e.element_type != ElementType.CONTAINER]
        if len(content) < 3:
            return findings

        sorted_els = sorted(content, key=lambda e: e.bbox["y"])
        gaps = []
        for i in range(len(sorted_els) - 1):
            gap = sorted_els[i + 1].bbox["y"] - (
                sorted_els[i].bbox["y"] + sorted_els[i].bbox["h"]
            )
            if gap >= 0:
                gaps.append(gap)

        if gaps:
            avg_gap = sum(gaps) / len(gaps)
            std_gap = (sum((g - avg_gap) ** 2 for g in gaps) / len(gaps)) ** 0.5
            if avg_gap > 0 and std_gap > avg_gap * 0.85:
                findings.append(
                    Finding(
                        id="LAY-GROUP-SPACING",
                        claim="Irregular vertical spacing weakens visual grouping",
                        evidence=(
                            f"Vertical gaps range from {min(gaps)}px to {max(gaps)}px "
                            f"(mean={avg_gap:.1f}px, std={std_gap:.1f}px)."
                        ),
                        severity=Severity.MEDIUM,
                        recommendation="Apply consistent intra-group spacing and wider inter-section margins.",
                        confidence=Confidence.PROBABLE,
                        category="poor_grouping",
                        agent_source="layout",
                    )
                )

        fields = [e for e in content if e.element_type == ElementType.TEXT_FIELD]
        headings = [e for e in content if e.element_type == ElementType.HEADING]
        if len(fields) >= 5 and len(headings) <= 1:
            findings.append(
                Finding(
                    id="LAY-GROUP-SECTIONS",
                    claim="Form displays many sequential fields without visual section grouping",
                    evidence=(
                        f"Detected {len(fields)} input fields under {len(headings)} heading(s) "
                        "with no clear section dividers."
                    ),
                    severity=Severity.MEDIUM,
                    recommendation=(
                        "Group related fields (e.g., Personal Info, Academic Details, Account) "
                        "under clear subheadings."
                    ),
                    confidence=Confidence.PROBABLE,
                    category="poor_grouping",
                    agent_source="layout",
                )
            )
        return findings
