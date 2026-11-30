"""WCAG 2.1 contrast ratio checker distinguishing preliminary screenshot sampling from DOM CSS."""

from typing import Optional
from config import Confidence, Config, Severity
from models.finding import Finding
from vision.color_analyzer import ColorAnalyzer


class ContrastChecker:
    """Checks foreground/background contrast against WCAG 2.1 AA thresholds."""

    def __init__(self, config: Config):
        self.config = config

    def check_text_contrast(
        self,
        fg_color: tuple[int, int, int],
        bg_color: tuple[int, int, int],
        is_large_text: bool = False,
        element_label: str = "text element",
        bbox: Optional[dict[str, int]] = None,
        from_dom: bool = False,
    ) -> Optional[Finding]:
        ratio = ColorAnalyzer.contrast_ratio(fg_color, bg_color)
        threshold = (
            self.config.contrast_ratio_aa_large
            if is_large_text
            else self.config.contrast_ratio_aa_normal
        )
        if ratio >= threshold:
            return None

        prefix = "" if from_dom else "Possible issue: "
        confidence = Confidence.VERIFIED if from_dom else Confidence.POSSIBLE
        suffix = (
            ""
            if from_dom
            else " Screenshot pixel colors are preliminary; verify actual CSS color values."
        )
        return Finding(
            id="ACC-CONTRAST",
            claim=f"{prefix}Low contrast on '{element_label}' ({ratio:.2f}:1 < {threshold}:1 WCAG AA)",
            evidence=f"Measured foreground RGB{fg_color} on background RGB{bg_color} -> {ratio:.2f}:1.{suffix}",
            evidence_region=bbox,
            severity=Severity.HIGH if ratio < 3.0 else Severity.MEDIUM,
            recommendation=f"Adjust foreground or background color to achieve at least {threshold}:1 contrast.",
            confidence=confidence,
            category="low_contrast",
            agent_source="accessibility",
        )
