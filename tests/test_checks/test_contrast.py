"""Unit tests for ContrastChecker."""

from checks.contrast import ContrastChecker
from config import Confidence, Config, Severity


def test_low_contrast_screenshot_is_possible_issue():
    checker = ContrastChecker(Config())
    finding = checker.check_text_contrast((204, 204, 204), (255, 255, 255), from_dom=False)
    assert finding is not None
    assert finding.severity == Severity.HIGH
    assert finding.confidence == Confidence.POSSIBLE
    assert "Possible issue" in finding.claim


def test_low_contrast_dom_is_verified():
    checker = ContrastChecker(Config())
    finding = checker.check_text_contrast((150, 150, 150), (255, 255, 255), from_dom=True)
    assert finding is not None
    assert finding.confidence == Confidence.VERIFIED


def test_good_contrast_passes():
    checker = ContrastChecker(Config())
    assert checker.check_text_contrast((0, 0, 0), (255, 255, 255)) is None
