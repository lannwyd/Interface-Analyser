"""Interface Perception Agent: detects controls, runs OCR, merges labels, and extracts RGB colors."""

from config import Config
from models.element import ElementType, UIElement
from state import EvaluationState
from vision.color_analyzer import ColorAnalyzer
from vision.element_detector import ElementDetector, bbox_overlap_ratio
from vision.image_loader import load_bgr_image
from vision.ocr_engine import OCREngine


def perception_agent(state: EvaluationState) -> dict:
    """Detect UI elements, extract grouped OCR text, promote unmatched labels, and extract RGB colors."""
    image = load_bgr_image(state["image_path"])
    if image is None:
        return {
            "elements": [],
            "ocr_texts": [],
            "image_width": 0,
            "image_height": 0,
            "errors": [f"Could not read image at '{state['image_path']}'."],
        }

    cfg = Config()
    img_h, img_w = image.shape[:2]
    elements = ElementDetector().detect_elements(image)

    ocr = OCREngine(confidence_threshold=cfg.ocr_confidence_threshold)
    ocr_texts = ocr.extract_text_regions(image)
    warnings: list[str] = []
    if ocr.last_warning:
        warnings.append(ocr.last_warning)

    # 1. Attach OCR text to enclosing detected controls
    matched_ocr_indices: set[int] = set()
    for elem in elements:
        if elem.element_type == ElementType.CONTAINER:
            continue
        texts_inside: list[str] = []
        confs: list[float] = []
        for idx, t in enumerate(ocr_texts):
            if bbox_overlap_ratio(t["bbox"], elem.bbox) >= 0.45:
                texts_inside.append(t["text"])
                confs.append(t["confidence"])
                matched_ocr_indices.add(idx)
        if texts_inside:
            elem.text = " ".join(texts_inside)
            elem.ocr_confidence = round(sum(confs) / len(confs), 1)

    # 2. Promote unmatched OCR text lines into LABEL / HEADING elements
    heights = [t["bbox"]["h"] for t in ocr_texts] or [14]
    median_text_h = sorted(heights)[len(heights) // 2]
    for idx, t in enumerate(ocr_texts):
        if idx in matched_ocr_indices:
            continue
        h = t["bbox"]["h"]
        elem_type = (
            ElementType.HEADING if h >= median_text_h * 1.35 and h >= 18 else ElementType.LABEL
        )
        elements.append(
            UIElement(
                id=f"ocr-{idx:04d}",
                element_type=elem_type,
                bbox=t["bbox"],
                text=t["text"],
                ocr_confidence=t["confidence"],
                font_size_estimate=float(h),
                is_interactive=False,
            )
        )

    # 3. Extract FG/BG RGB colors for each element
    for elem in elements:
        x, y, w, h = elem.bbox["x"], elem.bbox["y"], elem.bbox["w"], elem.bbox["h"]
        crop = image[max(0, y) : min(img_h, y + h), max(0, x) : min(img_w, x + w)]
        if crop.size > 0:
            elem.colors = ColorAnalyzer.extract_fg_bg_colors(crop, k=2)
            if elem.font_size_estimate is None and elem.text:
                elem.font_size_estimate = float(h) * 0.55

    result: dict = {
        "elements": elements,
        "ocr_texts": ocr_texts,
        "image_width": int(img_w),
        "image_height": int(img_h),
    }
    if warnings:
        result["warnings"] = warnings
    return result
