"""Left-margin and multi-column grid alignment checker."""

from config import Confidence, Config, Severity
from models.element import ElementType, UIElement
from models.finding import Finding


class AlignmentChecker:
    """Clusters left edges of form fields/labels and flags unintended off-grid offsets (respecting multi-column grids)."""

    def __init__(self, config: Config):
        self.tolerance = config.alignment_tolerance

    def check_left_alignment(self, elements: list[UIElement]) -> list[Finding]:
        # Evaluate vertical column alignment across inputs, dropdowns, and labels (excluding horizontal button rows).
        candidates = [
            e
            for e in elements
            if e.element_type in {ElementType.TEXT_FIELD, ElementType.LABEL, ElementType.DROPDOWN}
        ]
        if len(candidates) < 4:
            return []

        clusters = self._cluster_elements(candidates, self.tolerance)
        dominant_cluster = max(clusters, key=len)
        dominant_x = sum(e.bbox["x"] for e in dominant_cluster) / len(dominant_cluster)

        findings: list[Finding] = []
        for cluster in clusters:
            cx = sum(e.bbox["x"] for e in cluster) / len(cluster)
            offset = abs(cx - dominant_x)
            # Clean multi-element column (>1 item aligned cleanly) at a wide grid offset (>80px) is an intentional column.
            if len(cluster) >= 2 and offset > 80:
                continue
            if self.tolerance < offset <= 80 or (len(cluster) == 1 and len(clusters) > 2):
                for idx, outlier in enumerate(cluster[:3]):
                    findings.append(
                        Finding(
                            id=f"LAY-ALIGN-{len(findings) + 1}",
                            claim=f"Element '{outlier.text or outlier.id}' is misaligned relative to primary left margin",
                            evidence=(
                                f"Element left edge is x={outlier.bbox['x']}px while nearest grid column is "
                                f"x={dominant_x:.0f}px (offset {offset:.0f}px)."
                            ),
                            evidence_region=outlier.bbox,
                            severity=Severity.MEDIUM,
                            recommendation=f"Align element to the x={dominant_x:.0f}px grid column.",
                            confidence=Confidence.VERIFIED,
                            category="misalignment",
                            agent_source="layout",
                        )
                    )
        return findings[:3]

    @staticmethod
    def _cluster_elements(elements: list[UIElement], tolerance: int) -> list[list[UIElement]]:
        if not elements:
            return []
        sorted_els = sorted(elements, key=lambda e: e.bbox["x"])
        clusters: list[list[UIElement]] = [[sorted_els[0]]]
        for el in sorted_els[1:]:
            if el.bbox["x"] - clusters[-1][-1].bbox["x"] <= tolerance:
                clusters[-1].append(el)
            else:
                clusters.append([el])
        return clusters
