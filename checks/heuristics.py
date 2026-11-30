"""Deterministic rule engine mapping observable UI signals to Nielsen's 10 usability heuristics."""

from config import Confidence, Severity
from models.element import ElementType, UIElement
from models.finding import Finding

NIELSEN_HEURISTICS = {
    "H1": "Visibility of system status",
    "H2": "Match between system and the real world",
    "H3": "User control and freedom",
    "H4": "Consistency and standards",
    "H5": "Error prevention",
    "H6": "Recognition rather than recall",
    "H7": "Flexibility and efficiency of use",
    "H8": "Aesthetic and minimalist design",
    "H9": "Help users recognize, diagnose, and recover from errors",
    "H10": "Help and documentation",
}


class HeuristicEngine:
    """Applies deterministic Nielsen heuristic checks to perceived elements and OCR text."""

    def evaluate_all(
        self, elements: list[UIElement], ocr_texts: list[dict], has_url: bool = False
    ) -> list[Finding]:
        findings: list[Finding] = []
        findings.extend(self._check_visibility_of_status(elements, ocr_texts, has_url))
        findings.extend(self._check_user_control_and_freedom(elements, ocr_texts))
        findings.extend(self._check_error_prevention(elements, ocr_texts))
        findings.extend(self._check_aesthetic_minimalism(elements))
        findings.extend(self._check_navigation_clarity(ocr_texts))
        return findings

    def _check_visibility_of_status(
        self, elements: list[UIElement], ocr_texts: list[dict], has_url: bool
    ) -> list[Finding]:
        fields = [e for e in elements if e.element_type == ElementType.TEXT_FIELD]
        # Simple 2-field forms (e.g. Email + Password login) rarely require a step/progress indicator.
        if len(fields) < 3:
            return []
        status_keywords = (
            "step",
            "progress",
            "saved",
            "success",
            "error",
            "warning",
            "completed",
            "required",
        )
        joined = " ".join(t["text"].lower() for t in ocr_texts)
        if not any(kw in joined for kw in status_keywords):
            return [
                Finding(
                    id="HEU-H1-STATUS",
                    claim="Possible issue: No visible feedback, validation message, or progress state in screenshot",
                    evidence=(
                        f"Form contains {len(fields)} fields without visible status, progress, or feedback indicators. "
                        "Interaction testing is needed to confirm post-submit feedback."
                    ),
                    severity=Severity.HIGH,
                    recommendation="Provide clear inline validation, step progress, and confirmation feedback on action.",
                    confidence=Confidence.POSSIBLE,
                    category="missing_feedback",
                    heuristic=f"H1: {NIELSEN_HEURISTICS['H1']}",
                    agent_source="heuristic",
                )
            ]
        return []

    def _check_user_control_and_freedom(
        self, elements: list[UIElement], ocr_texts: list[dict]
    ) -> list[Finding]:
        buttons = [e for e in elements if e.element_type == ElementType.BUTTON]
        if not buttons:
            return []
        joined = " ".join((b.text or "").lower() for b in buttons) + " " + " ".join(
            t["text"].lower() for t in ocr_texts
        )
        exit_keywords = ("cancel", "back", "reset", "close", "previous")
        if len(buttons) == 1 and not any(kw in joined for kw in exit_keywords):
            return [
                Finding(
                    id="HEU-H3-ESCAPE",
                    claim="Possible issue: No visible Cancel, Back, or Reset control alongside primary action",
                    evidence=f"Detected {len(buttons)} button(s) without an obvious exit/undo label.",
                    evidence_region=buttons[0].bbox,
                    severity=Severity.LOW,
                    recommendation="Offer a clear Cancel or Back action so users can safely exit or undo.",
                    confidence=Confidence.POSSIBLE,
                    category="missing_escape",
                    heuristic=f"H3: {NIELSEN_HEURISTICS['H3']}",
                    agent_source="heuristic",
                )
            ]
        return []

    def _check_error_prevention(
        self, elements: list[UIElement], ocr_texts: list[dict]
    ) -> list[Finding]:
        fields = [e for e in elements if e.element_type == ElementType.TEXT_FIELD]
        # Simple 1-2 field forms (like login) have self-evident mandatory fields; check larger forms (>=3 fields).
        if len(fields) < 3:
            return []
        has_required_marker = any(
            "*" in t["text"] or "required" in t["text"].lower() for t in ocr_texts
        )
        if not has_required_marker:
            return [
                Finding(
                    id="HEU-H5-REQUIRED",
                    claim="Required form fields are not clearly indicated",
                    evidence=(
                        f"Detected {len(fields)} input fields with no visible '*' marker "
                        "or 'required' legend in OCR text."
                    ),
                    severity=Severity.HIGH,
                    recommendation="Mark mandatory fields consistently with '*' and add a legend near the top of the form.",
                    confidence=Confidence.PROBABLE,
                    category="missing_required_indicator",
                    heuristic=f"H5: {NIELSEN_HEURISTICS['H5']}",
                    agent_source="heuristic",
                )
            ]
        return []

    def _check_aesthetic_minimalism(self, elements: list[UIElement]) -> list[Finding]:
        non_containers = [e for e in elements if e.element_type != ElementType.CONTAINER]
        if len(non_containers) > 45:
            return [
                Finding(
                    id="HEU-H8-CLUTTER",
                    claim="Possible issue: High visual element density may create clutter",
                    evidence=f"Detected {len(non_containers)} distinct UI elements in a single viewport.",
                    severity=Severity.LOW,
                    recommendation="Reduce visual noise by hiding secondary controls or splitting content into clear steps.",
                    confidence=Confidence.POSSIBLE,
                    category="visual_clutter",
                    heuristic=f"H8: {NIELSEN_HEURISTICS['H8']}",
                    agent_source="heuristic",
                )
            ]
        return []

    def _check_navigation_clarity(self, ocr_texts: list[dict]) -> list[Finding]:
        top_texts = [t for t in ocr_texts if t["bbox"]["y"] < 90]
        if len(top_texts) >= 4:
            top_sorted = sorted(top_texts, key=lambda t: t["bbox"]["x"])
            tight_pairs = sum(
                1
                for i in range(len(top_sorted) - 1)
                if 0
                <= top_sorted[i + 1]["bbox"]["x"]
                - (top_sorted[i]["bbox"]["x"] + top_sorted[i]["bbox"]["w"])
                < 8
            )
            if tight_pairs >= 2:
                return [
                    Finding(
                        id="HEU-H2-NAV",
                        claim="Possible issue: Header navigation links appear tightly spaced without active state cues",
                        evidence=f"Found {tight_pairs} adjacent header text pairs separated by < 8px.",
                        severity=Severity.LOW,
                        recommendation="Increase spacing between navigation items and highlight the active page.",
                        confidence=Confidence.POSSIBLE,
                        category="cramped_navigation",
                        heuristic=f"H2: {NIELSEN_HEURISTICS['H2']}",
                        agent_source="heuristic",
                    )
                ]
        return []
