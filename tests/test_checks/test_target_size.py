"""Unit tests for TargetSizeChecker."""

from checks.target_size import TargetSizeChecker
from config import Config, Severity
from models.element import ElementType, UIElement


def test_tiny_radio_flagged():
    el = UIElement(
        id="r1",
        element_type=ElementType.RADIO,
        bbox={"x": 10, "y": 10, "w": 20, "h": 20},
        is_interactive=True,
    )
    findings = TargetSizeChecker(Config()).check_interactive_targets([el])
    assert len(findings) == 1
    assert findings[0].severity == Severity.HIGH


def test_adequate_button_passes():
    el = UIElement(
        id="b1",
        element_type=ElementType.BUTTON,
        bbox={"x": 10, "y": 10, "w": 120, "h": 46},
        is_interactive=True,
    )
    assert TargetSizeChecker(Config()).check_interactive_targets([el]) == []
