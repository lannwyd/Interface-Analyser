"""Visual consistency checks across buttons (heights, corner shapes, and fill colors)."""

import math
from config import Confidence, Severity
from models.element import UIElement
from models.finding import Finding


class ConsistencyChecker:
    """Detects mismatched heights, shapes/corner-roundness, and fill colors across action buttons."""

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
            if b.style_meta is not None
        ]
        shape_diff = (max(roundnesses) - min(roundnesses)) if len(roundnesses) >= 2 else 0.0

        fills = [
            b.style_meta["fill_rgb"]
            for b in buttons
            if b.style_meta and b.style_meta.get("fill_rgb")
        ]
        max_color_dist = 0.0
        if len(fills) >= 2:
            for i in range(len(fills)):
                for j in range(i + 1, len(fills)):
                    c1, c2 = fills[i], fills[j]
                    dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(c1, c2)))
                    max_color_dist = max(max_color_dist, dist)

        if shape_diff > 0.18 or max_color_dist > 65.0:
            parts = []
            if shape_diff > 0.18:
                parts.append(f"corner-roundness {min(roundnesses):.2f} vs {max(roundnesses):.2f}")
            if max_color_dist > 65.0:
                parts.append(f"fill colors {fills} (RGB distance {max_color_dist:.0f})")
            findings.append(
                Finding(
                    id="HEU-BTN-STYLE",
                    claim="Action buttons have inconsistent shapes and/or colors",
                    evidence=f"Detected mismatched button styling: {', '.join(parts)}.",
                    evidence_region=self._union_bbox(buttons),
                    severity=Severity.MEDIUM,
                    recommendation="Use a consistent button shape/radius and meaningful primary vs. secondary visual hierarchy.",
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
