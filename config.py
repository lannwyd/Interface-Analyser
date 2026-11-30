"""Global configuration, documented severity scale, confidence levels, and thresholds."""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class Severity(str, Enum):
    """Documented severity scale matching the workshop report standard."""

    HIGH = "high"       # Blocks or seriously risks task completion
    MEDIUM = "medium"   # Causes notable friction or error risk
    LOW = "low"         # Minor inconsistency or polish issue


class Confidence(str, Enum):
    """Verification status distinguishing measured evidence from screenshot-only hypotheses."""

    VERIFIED = "verified"           # Measured directly with hard pixel or DOM evidence
    PROBABLE = "probable"           # Strong geometric or heuristic evidence
    POSSIBLE = "possible issue"     # Screenshot alone lacks enough evidence; verify further


@dataclass
class Config:
    """Centralized rule thresholds and directory configuration."""

    # WCAG 2.1 contrast thresholds
    contrast_ratio_aa_normal: float = 4.5
    contrast_ratio_aa_large: float = 3.0
    # Minimum interactive target size (px) — WCAG 2.2 AA 2.5.8 desktop minimum is 24x24px
    min_target_size: int = 24
    # Minimum readable font height estimate (px)
    min_font_size_px: float = 11.0
    # Alignment & spacing tolerances (px)
    alignment_tolerance: int = 6
    spacing_tolerance: int = 8
    # OCR confidence threshold (0–100)
    ocr_confidence_threshold: int = 55
    # Paths
    output_dir: Path = Path("output")
    examples_dir: Path = Path("data/examples")
    demo_dir: Path = Path("demo")
