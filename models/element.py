"""Detected UI element schema shared across Perception, Layout, Accessibility, and Heuristic agents."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class ElementType(str, Enum):
    BUTTON = "button"
    TEXT_FIELD = "text_field"
    LABEL = "label"
    MENU = "menu"
    ICON = "icon"
    IMAGE = "image"
    LINK = "link"
    CHECKBOX = "checkbox"
    RADIO = "radio"
    DROPDOWN = "dropdown"
    HEADING = "heading"
    PARAGRAPH = "paragraph"
    CONTAINER = "container"
    UNKNOWN = "unknown"


class UIElement(BaseModel):
    """Represents a single UI element detected from a screenshot."""

    id: str
    element_type: ElementType
    bbox: dict[str, int] = Field(description="{x, y, w, h} in pixels")
    text: Optional[str] = None
    ocr_confidence: Optional[float] = None
    colors: Optional[dict[str, tuple[int, int, int]]] = Field(
        default=None,
        description="{foreground: (R, G, B), background: (R, G, B)}",
    )
    style_meta: Optional[dict] = Field(
        default=None,
        description="Visual style features: corner_roundness, is_filled, brightness, saturation, aspect_ratio",
    )
    font_size_estimate: Optional[float] = None
    is_interactive: bool = False
