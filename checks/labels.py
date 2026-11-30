"""Label presence, proximity, and clarity checks for form fields."""

from config import Confidence, Severity
from models.element import ElementType, UIElement
from models.finding import Finding

AMBIGUOUS_SINGLE_WORDS = {
    "name",
    "date",
    "code",
    "id",
    "type",
    "value",
    "input",
    "info",
    "data",
    "item",
}
GENERIC_PLACEHOLDERS = {"enter here", "choose", "select", "type here", "input"}


class LabelChecker:
    """Verifies that text fields have nearby clear labels and helpful placeholders."""

    def check_field_labels(self, elements: list[UIElement]) -> list[Finding]:
        findings: list[Finding] = []
        text_fields = [e for e in elements if e.element_type == ElementType.TEXT_FIELD]
        labels = [e for e in elements if e.element_type in {ElementType.LABEL, ElementType.HEADING}]
        if not labels:
            # Without OCR/label elements we cannot prove an external label is absent from pixels alone.
            return []

        for field in text_fields:
            matched_label = next((lbl for lbl in labels if self._is_label_for(lbl, field)), None)
            if not matched_label:
                findings.append(
                    Finding(
                        id=f"HEU-LABEL-{field.id}",
                        claim=f"Text field at ({field.bbox['x']}, {field.bbox['y']}) lacks a visible external label",
                        evidence="No text label found directly above or to the left of the input box.",
                        evidence_region=field.bbox,
                        severity=Severity.MEDIUM,
                        recommendation="Add a persistent, descriptive <label> positioned consistently above or beside the field.",
                        confidence=Confidence.PROBABLE,
                        category="missing_label",
                        heuristic="H6: Recognition rather than recall",
                        agent_source="heuristic",
                    )
                )
            elif matched_label.text and matched_label.text.strip().lower() in AMBIGUOUS_SINGLE_WORDS:
                findings.append(
                    Finding(
                        id=f"HEU-AMBIG-{matched_label.id}",
                        claim=f"Possible issue: Field label '{matched_label.text}' is short and may be ambiguous in context",
                        evidence=f"Single-word label '{matched_label.text}' lacks format or semantic clarification.",
                        evidence_region=matched_label.bbox,
                        severity=Severity.LOW,
                        recommendation=(
                            f"Clarify '{matched_label.text}' (e.g., 'Full Name' or 'Date of Birth') "
                            "so expected input is unambiguous."
                        ),
                        confidence=Confidence.POSSIBLE,
                        category="ambiguous_label",
                        heuristic="H2: Match between system and the real world",
                        agent_source="heuristic",
                    )
                )

            if field.text and field.text.strip().lower() in GENERIC_PLACEHOLDERS:
                findings.append(
                    Finding(
                        id=f"HEU-PLACEHOLDER-{field.id}",
                        claim=f"Placeholder '{field.text}' provides no format guidance",
                        evidence=f"Input field displays generic placeholder text '{field.text}'.",
                        evidence_region=field.bbox,
                        severity=Severity.LOW,
                        recommendation="Replace generic placeholder text with a concrete format example (e.g., 'jane@university.edu').",
                        confidence=Confidence.PROBABLE,
                        category="unclear_placeholder",
                        heuristic="H10: Help and documentation",
                        agent_source="heuristic",
                    )
                )
        return findings

    @staticmethod
    def _is_label_for(label: UIElement, field: UIElement) -> bool:
        lx, ly, lw, lh = label.bbox["x"], label.bbox["y"], label.bbox["w"], label.bbox["h"]
        fx, fy = field.bbox["x"], field.bbox["y"]
        above = abs(lx - fx) < 120 and 0 <= fy - (ly + lh) <= 36
        left = abs(ly - fy) < 20 and 0 <= fx - (lx + lw) <= 40
        return above or left
