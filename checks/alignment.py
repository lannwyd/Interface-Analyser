"""Left-margin and column grid alignment checker."""

from config import Confidence, Config, Severity
from models.element import ElementType, UIElement
from models.finding import Finding


class AlignmentChecker:
    """Clusters left edges of controls/labels and flags misaligned offsets."""

    def __init__(self, config: Config):
        self.tolerance = config.alignment_tolerance

    def check_left_alignment(self, elements: list[UIElement]) -> list[Finding]:
        candidates = [
            e
            for e in elements
            if e.element_type
            in {ElementType.TEXT_FIELD, ElementType.LABEL, ElementType.BUTTON, ElementType.DROPDOWN}
        ]
        if len(candidates) < 4:
            return []

        left_edges = [e.bbox["x"] for e in candidates]
        clusters = self._cluster_values(left_edges, self.tolerance)
        dominant_cluster = max(clusters, key=len)
        dominant_x = sum(dominant_cluster) / len(dominant_cluster)
        outliers = [
            e for e in candidates if abs(e.bbox["x"] - dominant_x) > self.tolerance * 2
        ]

        findings: list[Finding] = []
        if len(clusters) > 3 and outliers:
            slight_offsets = [
                e for e in outliers if self.tolerance < abs(e.bbox["x"] - dominant_x) <= 80
            ]
            target_list = slight_offsets if slight_offsets else outliers[:1]
            for idx, outlier in enumerate(target_list[:3]):
                findings.append(
                    Finding(
                        id=f"LAY-ALIGN-{idx + 1}",
                        claim=f"Element '{outlier.text or outlier.id}' is misaligned relative to primary left margin",
                        evidence=(
                            f"Element left edge is x={outlier.bbox['x']}px while dominant margin is "
                            f"x={dominant_x:.0f}px (offset {abs(outlier.bbox['x'] - dominant_x):.0f}px)."
                        ),
                        evidence_region=outlier.bbox,
                        severity=Severity.MEDIUM,
                        recommendation=f"Align element to the dominant x={dominant_x:.0f}px grid column.",
                        confidence=Confidence.VERIFIED,
                        category="misalignment",
                        agent_source="layout",
                    )
                )
        return findings

    @staticmethod
    def _cluster_values(values: list[int], tolerance: int) -> list[list[int]]:
        if not values:
            return []
        sorted_vals = sorted(values)
        clusters: list[list[int]] = [[sorted_vals[0]]]
        for v in sorted_vals[1:]:
            if v - clusters[-1][-1] <= tolerance:
                clusters[-1].append(v)
            else:
                clusters.append([v])
        return clusters
