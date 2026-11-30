"""Unit tests for AlignmentChecker."""

from checks.alignment import AlignmentChecker
from config import Config
from models.element import ElementType, UIElement


def test_empty_elements_safe():
    assert AlignmentChecker(Config()).check_left_alignment([]) == []


def test_detects_misaligned_form_fields():
    els = [
        UIElement(id="1", element_type=ElementType.TEXT_FIELD, bbox={"x": 50, "y": 10, "w": 200, "h": 35}),
        UIElement(id="2", element_type=ElementType.TEXT_FIELD, bbox={"x": 50, "y": 60, "w": 200, "h": 35}),
        UIElement(id="3", element_type=ElementType.TEXT_FIELD, bbox={"x": 50, "y": 110, "w": 200, "h": 35}),
        UIElement(id="4", element_type=ElementType.TEXT_FIELD, bbox={"x": 75, "y": 160, "w": 200, "h": 35}),
        UIElement(id="5", element_type=ElementType.TEXT_FIELD, bbox={"x": 95, "y": 210, "w": 200, "h": 35}),
        UIElement(id="6", element_type=ElementType.BUTTON, bbox={"x": 115, "y": 260, "w": 100, "h": 40}),
    ]
    findings = AlignmentChecker(Config()).check_left_alignment(els)
    assert len(findings) >= 1
    assert findings[0].category == "misalignment"


def test_clean_two_column_grid_passes():
    els = [
        UIElement(id="1", element_type=ElementType.TEXT_FIELD, bbox={"x": 350, "y": 100, "w": 250, "h": 38}),
        UIElement(id="2", element_type=ElementType.TEXT_FIELD, bbox={"x": 350, "y": 180, "w": 250, "h": 38}),
        UIElement(id="3", element_type=ElementType.TEXT_FIELD, bbox={"x": 650, "y": 100, "w": 250, "h": 38}),
        UIElement(id="4", element_type=ElementType.DROPDOWN, bbox={"x": 650, "y": 180, "w": 250, "h": 38}),
    ]
    assert AlignmentChecker(Config()).check_left_alignment(els) == []
