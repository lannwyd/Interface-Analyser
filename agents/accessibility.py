"""Accessibility Agent: checks text contrast, target size, and readable font sizing."""

from checks.contrast import ContrastChecker
from checks.target_size import TargetSizeChecker
from config import Confidence, Config, Severity
from models.element import ElementType
from models.finding import Finding
from state import EvaluationState


def accessibility_agent(state: EvaluationState) -> dict:
    """Run deterministic WCAG accessibility checks on perceived elements."""
    cfg = Config()
    elements = state.get("elements", [])
    findings: list[Finding] = []

    contrast_checker = ContrastChecker(cfg)
    for elem in elements:
        if elem.colors and elem.text:
            is_large = elem.element_type == ElementType.HEADING or (elem.font_size_estimate or 0) >= 24
            finding = contrast_checker.check_text_contrast(
                fg_color=elem.colors["foreground"],
                bg_color=elem.colors["background"],
                is_large_text=is_large,
                element_label=elem.text[:30],
                bbox=elem.bbox,
                from_dom=False,
            )
            if finding:
                finding.id = f"ACC-CONTRAST-{elem.id}"
                findings.append(finding)

        if elem.text and elem.font_size_estimate and elem.font_size_estimate < cfg.min_font_size_px:
            findings.append(
                Finding(
                    id=f"ACC-FONTSIZE-{elem.id}",
                    claim=f"Possible issue: Text '{elem.text[:25]}' appears very small (~{elem.font_size_estimate:.0f}px)",
                    evidence=f"Estimated text height {elem.font_size_estimate:.1f}px < {cfg.min_font_size_px}px minimum.",
                    evidence_region=elem.bbox,
                    severity=Severity.LOW,
                    recommendation="Ensure body and control text is at least 12–14px for readability.",
                    confidence=Confidence.POSSIBLE,
                    category="small_text",
                    agent_source="accessibility",
                )
            )

    findings.extend(TargetSizeChecker(cfg).check_interactive_targets(elements))
    return {"accessibility_findings": findings}
