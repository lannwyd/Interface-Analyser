"""Shared fixtures generating clean temporary UI screenshots, elements, and findings."""

from pathlib import Path
import pytest
from PIL import Image, ImageDraw
from config import Confidence, Severity
from models.element import ElementType, UIElement
from models.finding import Finding


@pytest.fixture
def synthetic_form_image(tmp_path: Path) -> Path:
    """Create a realistic synthetic form PNG with known layout, button, and target issues."""
    img = Image.new("RGB", (600, 480), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Header bar
    draw.rectangle([0, 0, 600, 50], fill=(30, 58, 138))
    draw.text((20, 18), "UNIVERSITY PORTAL", fill=(255, 255, 255))

    # Card container
    draw.rectangle([40, 70, 560, 440], outline=(203, 213, 225), width=2)
    draw.text((70, 90), "Student Registration", fill=(15, 23, 42))

    # Misaligned inputs with light gray borders (#cccccc)
    draw.rectangle([70, 140, 510, 178], outline=(180, 180, 180), width=2)
    draw.rectangle([95, 200, 510, 238], outline=(180, 180, 180), width=2)
    draw.rectangle([120, 260, 510, 298], outline=(180, 180, 180), width=2)

    # Tiny radio square
    draw.rectangle([70, 320, 90, 340], outline=(80, 80, 80), width=2)

    # Inconsistent buttons (different heights and shapes/colors)
    draw.rectangle([70, 370, 200, 415], fill=(29, 78, 216))   # height 45, sharp blue
    draw.rounded_rectangle([220, 375, 340, 405], radius=14, fill=(15, 118, 110))  # height 30, pill teal

    out = tmp_path / "synthetic_form.png"
    img.save(out)
    return out


@pytest.fixture
def sample_finding() -> Finding:
    return Finding(
        id="TEST-001",
        claim="Low contrast on placeholder",
        evidence="Contrast 1.6:1 < 4.5:1",
        evidence_region={"x": 70, "y": 140, "w": 200, "h": 38},
        severity=Severity.HIGH,
        recommendation="Darken placeholder color",
        confidence=Confidence.VERIFIED,
        category="low_contrast",
        agent_source="accessibility",
    )


@pytest.fixture
def sample_elements() -> list[UIElement]:
    return [
        UIElement(
            id="lbl-1",
            element_type=ElementType.LABEL,
            bbox={"x": 50, "y": 100, "w": 80, "h": 18},
            text="Name",
        ),
        UIElement(
            id="fld-1",
            element_type=ElementType.TEXT_FIELD,
            bbox={"x": 50, "y": 122, "w": 300, "h": 38},
            is_interactive=True,
        ),
        UIElement(
            id="fld-2",
            element_type=ElementType.TEXT_FIELD,
            bbox={"x": 50, "y": 190, "w": 300, "h": 38},
            is_interactive=True,
        ),
    ]
