"""Computer vision and OCR utilities for interface perception and evidence annotation."""

from vision.color_analyzer import ColorAnalyzer
from vision.element_detector import ElementDetector, bbox_overlap_ratio, compute_iou
from vision.image_loader import load_bgr_image, load_pil_image
from vision.ocr_engine import OCREngine
from vision.overlay import OverlayRenderer

__all__ = [
    "ColorAnalyzer",
    "ElementDetector",
    "OCREngine",
    "OverlayRenderer",
    "bbox_overlap_ratio",
    "compute_iou",
    "load_bgr_image",
    "load_pil_image",
]
