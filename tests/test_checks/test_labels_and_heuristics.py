"""Unit tests for LabelChecker and HeuristicEngine."""

from checks.heuristics import HeuristicEngine
from checks.labels import LabelChecker
from config import Confidence
from models.element import ElementType, UIElement


def test_label_checker_flags_unlabelled_field_and_ambiguous_label():
    els = [
        UIElement(id="l1", element_type=ElementType.LABEL, bbox={"x": 50, "y": 80, "w": 50, "h": 16}, text="Date"),
        UIElement(id="f1", element_type=ElementType.TEXT_FIELD, bbox={"x": 50, "y": 102, "w": 250, "h": 36}, text="Enter here"),
        UIElement(id="f2", element_type=ElementType.TEXT_FIELD, bbox={"x": 50, "y": 200, "w": 250, "h": 36}),
    ]
    findings = LabelChecker().check_field_labels(els)
    cats = {f.category for f in findings}
    assert "ambiguous_label" in cats
    assert "unclear_placeholder" in cats
    assert "missing_label" in cats


def test_heuristic_engine_marks_static_feedback_as_possible_issue():
    fields = [
        UIElement(id="f1", element_type=ElementType.TEXT_FIELD, bbox={"x": 40, "y": 50, "w": 200, "h": 36}),
        UIElement(id="f2", element_type=ElementType.TEXT_FIELD, bbox={"x": 40, "y": 100, "w": 200, "h": 36}),
        UIElement(id="f3", element_type=ElementType.TEXT_FIELD, bbox={"x": 40, "y": 150, "w": 200, "h": 36}),
    ]
    ocr = [{"text": "Full Name", "bbox": {"x": 40, "y": 30, "w": 70, "h": 14}, "confidence": 90.0}]
    findings = HeuristicEngine().evaluate_all(fields, ocr)
    status_findings = [f for f in findings if f.category == "missing_feedback"]
    assert len(status_findings) == 1
    assert status_findings[0].confidence == Confidence.POSSIBLE
    assert any(f.category == "missing_required_indicator" for f in findings)


def test_heuristic_engine_skips_progress_and_required_noise_on_two_field_login():
    fields = [
        UIElement(id="f1", element_type=ElementType.TEXT_FIELD, bbox={"x": 40, "y": 50, "w": 200, "h": 36}),
        UIElement(id="f2", element_type=ElementType.TEXT_FIELD, bbox={"x": 40, "y": 100, "w": 200, "h": 36}),
    ]
    findings = HeuristicEngine().evaluate_all(fields, [])
    assert not any(f.category in {"missing_feedback", "missing_required_indicator"} for f in findings)
