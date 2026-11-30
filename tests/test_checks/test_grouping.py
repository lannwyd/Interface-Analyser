"""Unit tests for GroupingChecker."""

from checks.grouping import GroupingChecker
from models.element import ElementType, UIElement


def test_flags_flat_ungrouped_form():
    fields = [
        UIElement(
            id=f"f{i}",
            element_type=ElementType.TEXT_FIELD,
            bbox={"x": 40, "y": 50 + i * 50, "w": 300, "h": 36},
        )
        for i in range(6)
    ]
    findings = GroupingChecker().check_visual_grouping(fields)
    assert any(f.category == "poor_grouping" for f in findings)
