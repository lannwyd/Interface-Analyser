"""Unit tests for vision utilities: ColorAnalyzer (BGR/RGB), ElementDetector, OCREngine, Overlay."""

import numpy as np
from PIL import Image
from config import Confidence, Severity
from models.finding import Finding
from vision.color_analyzer import ColorAnalyzer
from vision.element_detector import ElementDetector, compute_iou
from vision.image_loader import load_bgr_image, load_pil_image
from vision.ocr_engine import OCREngine
from vision.overlay import OverlayRenderer


def test_contrast_ratio_black_on_white():
    ratio = ColorAnalyzer.contrast_ratio((0, 0, 0), (255, 255, 255))
    assert round(ratio, 2) == 21.0


def test_bgr_vs_rgb_luminance_correctness():
    # Pure Red in BGR is (0, 0, 255); after BGR->RGB it is (255, 0, 0).
    bgr_red = np.zeros((20, 20, 3), dtype=np.uint8)
    bgr_red[:, :] = (0, 0, 255)
    # Add a 20% white stripe as minority foreground
    bgr_red[0:4, :] = (255, 255, 255)

    colors = ColorAnalyzer.extract_fg_bg_colors(bgr_red, k=2)
    assert colors["background"][0] > 200  # R channel in RGB
    assert colors["background"][2] < 20   # B channel in RGB
    assert colors["foreground"][0] > 200 and colors["foreground"][1] > 200


def test_extract_fg_bg_uniform_region_no_crash():
    solid = np.full((15, 15, 3), 240, dtype=np.uint8)
    colors = ColorAnalyzer.extract_fg_bg_colors(solid, k=2)
    assert colors["foreground"] == (240, 240, 240)
    assert colors["background"] == (240, 240, 240)


def test_element_detector_detects_widgets(synthetic_form_image):
    import cv2

    img = cv2.imread(str(synthetic_form_image))
    elements = ElementDetector().detect_elements(img)
    assert len(elements) >= 3


def test_compute_iou():
    box = {"x": 10, "y": 10, "w": 100, "h": 50}
    assert compute_iou(box, box) == 1.0
    far = {"x": 500, "y": 500, "w": 20, "h": 20}
    assert compute_iou(box, far) == 0.0


def test_ocr_engine_handles_blank_and_missing_binary_gracefully():
    blank = np.full((60, 120, 3), 255, dtype=np.uint8)
    engine = OCREngine()
    regions = engine.extract_text_regions(blank)
    assert isinstance(regions, list)


def test_overlay_renderer_draws_boxes(synthetic_form_image):
    src = Image.open(synthetic_form_image)
    finding = Finding(
        id="ACC-001",
        claim="Small target",
        evidence="20x20px",
        evidence_region={"x": 70, "y": 320, "w": 20, "h": 20},
        severity=Severity.HIGH,
        recommendation="Resize to 44x44px",
        confidence=Confidence.VERIFIED,
        agent_source="accessibility",
    )
    out = OverlayRenderer().annotate_findings(src, [finding])
    assert out.size == src.size
    assert out.mode == "RGB"


def test_image_loader_handles_bytes_and_paths(synthetic_form_image):
    raw_bytes = synthetic_form_image.read_bytes()
    pil_img = load_pil_image(raw_bytes)
    assert pil_img.mode == "RGB"
    bgr = load_bgr_image(synthetic_form_image)
    assert bgr is not None and bgr.shape[2] == 3
    assert load_bgr_image("/nonexistent/file.png") is None
