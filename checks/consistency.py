"""Visual consistency checks across buttons and sibling controls."""

from config import Confidence, Severity
from models.element import UIElement
from models.finding import Finding


class ConsistencyChecker:
    """Detects mismatched heights, shapes/corner-roundness, and styling across action buttons."""

    def check_button_consistency(self, buttons: list[UIElement]) -> list[Finding]:
        if len(buttons) < 2:
            return []
        findings: list[Finding] = []
        heights = [b.bbox["h"] for b in buttons]
        if max(heights) - min(heights) > 8:
            findings.append(
                Finding(
                    id="HEU-BTN-SIZE",
                    claim="Action buttons have inconsistent heights",
                    evidence=f"Detected {len(buttons)} buttons with heights from {min(heights)}px to {max(heights)}px.",
                    evidence_region=self._union_bbox(buttons),
                    severity=Severity.MEDIUM,
                    recommendation="Standardize button height and padding across primary and secondary actions.",
                    confidence=Confidence.VERIFIED,
                    category="inconsistent_buttons",
                    heuristic="H4: Consistency and standards",
                    agent_source="heuristic",
                )
            )

        roundnesses = [
            b.style_meta.get("corner_roundness", 0.0)
            for b in buttons
            if b.style_meta
        ]
        if len(roundnesses) >= 2 and (max(roundnesses) - min(roundnesses)) > 0.18:
            findings.append(
                Finding(
                    id="HEU-BTN-SHAPE",
                    claim="Action buttons use inconsistent corner styles/shapes",
                    evidence=f"Button corner-roundness scores vary from {min(roundnesses):.2f} to {max(roundnesses):.2f}.",
                    evidence_region=self._union_bbox(buttons),
                    severity=Severity.LOW,
                    recommendation="Use a consistent border-radius and visual hierarchy for primary vs. secondary buttons.",
                    confidence=Confidence.PROBABLE,
                    category="inconsistent_buttons",
                    heuristic="H4: Consistency and standards",
                    agent_source="heuristic",
                )
            )
        return findings

    @staticmethod
    def _union_bbox(elements: list[UIElement]) -> dict[str, int]:
        x1 = min(e.bbox["x"] for e in elements)
        y1 = min(e.bbox["y"] for e in elements)
        x2 = max(e.bbox["x"] + e.bbox["w"] for e in elements)
        y2 = max(e.bbox["y"] + e.bbox["h"] for e in elements)
        return {"x": x1, "y": y1, "w": x2 - x1, "h": y2 - y1}
