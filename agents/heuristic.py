"""Heuristic Evaluation Agent: applies Nielsen's heuristics, style consistency, and label checks."""

from checks.consistency import ConsistencyChecker
from checks.heuristics import HeuristicEngine
from checks.labels import LabelChecker
from models.element import ElementType
from models.finding import Finding
from state import EvaluationState


def heuristic_agent(state: EvaluationState) -> dict:
    """Evaluate interface against Nielsen's heuristics and form usability patterns."""
    elements = state.get("elements", [])
    ocr_texts = state.get("ocr_texts", [])
    findings: list[Finding] = []

    findings.extend(
        HeuristicEngine().evaluate_all(elements, ocr_texts, has_url=bool(state.get("url")))
    )
    buttons = [e for e in elements if e.element_type == ElementType.BUTTON]
    findings.extend(ConsistencyChecker().check_button_consistency(buttons))
    findings.extend(LabelChecker().check_field_labels(elements))

    return {"heuristic_findings": findings}
