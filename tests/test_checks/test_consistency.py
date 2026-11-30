"""Unit tests for ConsistencyChecker."""

from checks.consistency import ConsistencyChecker
from models.element import ElementType, UIElement


def test_inconsistent_buttons_height_and_shape():
    b1 = UIElement(
        id="b1",
        element_type=ElementType.BUTTON,
        bbox={"x": 40, "y": 300, "w": 120, "h": 46},
        style_meta={"corner_roundness": 0.05, "fill_rgb": (37, 99, 235)},
    )
    b2 = UIElement(
        id="b2",
        element_type=ElementType.BUTTON,
        bbox={"x": 180, "y": 305, "w": 100, "h": 30},
        style_meta={"corner_roundness": 0.65, "fill_rgb": (15, 118, 110)},
    )
    findings = ConsistencyChecker().check_button_consistency([b1, b2])
    assert len(findings) == 2
    assert all(f.category == "inconsistent_buttons" for f in findings)
