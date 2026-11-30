"""Minimum interactive target size accessibility checker."""

from config import Confidence, Config, Severity
from models.element import UIElement
from models.finding import Finding


class TargetSizeChecker:
    """Flags buttons, links, checkboxes, radios, and inputs smaller than the configured target size."""

    def __init__(self, config: Config):
        self.min_size = config.min_target_size

    def check_interactive_targets(self, elements: list[UIElement]) -> list[Finding]:
        findings: list[Finding] = []
        for el in elements:
            if not el.is_interactive:
                continue
            w, h = el.bbox["w"], el.bbox["h"]
            if w <= 0 or h <= 0:
                continue
            # Wide desktop text inputs >= 28px tall have large horizontal hit areas; flag cramped inputs (< 28px) or compact controls (< 44px).
            if el.element_type.value == "text_field" and w >= 120 and h >= 28:
                continue
            if w < self.min_size or h < self.min_size:
                findings.append(
                    Finding(
                        id=f"ACC-TARGET-{el.id}",
                        claim=f"Interactive target '{el.text or el.element_type.value}' is smaller than {self.min_size}px",
                        evidence=f"Bounding box dimensions: {w}x{h}px (minimum recommended: {self.min_size}x{self.min_size}px).",
                        evidence_region=el.bbox,
                        severity=Severity.HIGH if (w < 24 or h < 24) else Severity.MEDIUM,
                        recommendation=(
                            f"Increase clickable/tappable area to at least {self.min_size}x{self.min_size}px "
                            "via padding or sizing."
                        ),
                        confidence=Confidence.VERIFIED,
                        category="small_target",
                        agent_source="accessibility",
                    )
                )
        return findings
