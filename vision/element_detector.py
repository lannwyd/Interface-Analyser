"""OpenCV contour-based UI element detection, geometric classification, and IoU deduplication."""

import cv2
import numpy as np
from models.element import ElementType, UIElement


def compute_iou(a: dict[str, int], b: dict[str, int]) -> float:
    """Intersection over Union between two {x, y, w, h} bounding boxes."""
    ax1, ay1, ax2, ay2 = a["x"], a["y"], a["x"] + a["w"], a["y"] + a["h"]
    bx1, by1, bx2, by2 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    if inter == 0:
        return 0.0
    area_a = max(1, a["w"] * a["h"])
    area_b = max(1, b["w"] * b["h"])
    return inter / float(area_a + area_b - inter)


def bbox_overlap_ratio(inner: dict[str, int], outer: dict[str, int]) -> float:
    """Fraction of `inner` box area covered by `outer`."""
    ix1 = max(inner["x"], outer["x"])
    iy1 = max(inner["y"], outer["y"])
    ix2 = min(inner["x"] + inner["w"], outer["x"] + outer["w"])
    iy2 = min(inner["y"] + inner["h"], outer["y"] + outer["h"])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    return inter / float(max(1, inner["w"] * inner["h"]))


class ElementDetector:
    """Detects candidate UI widgets (buttons, inputs, small controls, containers) via OpenCV."""

    def detect_elements(self, image_bgr: np.ndarray) -> list[UIElement]:
        if image_bgr is None or image_bgr.size == 0:
            return []

        img_h, img_w = image_bgr.shape[:2]
        gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        # Low Canny thresholds detect light-gray input borders (#ddd) on white surfaces.
        edges = cv2.Canny(blurred, 15, 60)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        closed = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, kernel)
        contours, _ = cv2.findContours(closed, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

        raw_elements: list[UIElement] = []
        for idx, contour in enumerate(contours):
            x, y, w, h = cv2.boundingRect(contour)
            if w < 12 or h < 12:
                continue
            if w > img_w * 0.96 and h > img_h * 0.96:
                continue

            crop = image_bgr[y : y + h, x : x + w]
            elem_type, style_meta = self._classify_region(w, h, crop)
            if elem_type == ElementType.UNKNOWN and (w < 25 or h < 20):
                continue

            raw_elements.append(
                UIElement(
                    id=f"elem-{idx:04d}",
                    element_type=elem_type,
                    bbox={"x": int(x), "y": int(y), "w": int(w), "h": int(h)},
                    style_meta=style_meta,
                    is_interactive=elem_type
                    in {
                        ElementType.BUTTON,
                        ElementType.TEXT_FIELD,
                        ElementType.CHECKBOX,
                        ElementType.RADIO,
                        ElementType.DROPDOWN,
                    },
                )
            )

        return self._deduplicate(raw_elements)

    def _classify_region(self, w: int, h: int, crop_bgr: np.ndarray) -> tuple[ElementType, dict]:
        aspect = w / max(h, 1)
        mean_bgr = crop_bgr.mean(axis=(0, 1)) if crop_bgr.size else np.array([255, 255, 255])
        brightness = float(mean_bgr.mean())
        saturation = (
            float(cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2HSV)[:, :, 1].mean())
            if crop_bgr.size
            else 0.0
        )
        corner_roundness = self._estimate_corner_roundness(crop_bgr)

        style_meta = {
            "is_filled": saturation > 35 or brightness < 210,
            "brightness": round(brightness, 1),
            "saturation": round(saturation, 1),
            "corner_roundness": round(corner_roundness, 2),
            "aspect_ratio": round(aspect, 2),
        }

        if 12 <= w <= 34 and 12 <= h <= 34 and 0.75 <= aspect <= 1.35:
            if self._is_closed_toggle_control(crop_bgr):
                return (
                    ElementType.RADIO if corner_roundness > 0.25 else ElementType.CHECKBOX
                ), style_meta
            return ElementType.UNKNOWN, style_meta

        if h >= 120 and w >= 200:
            return ElementType.CONTAINER, style_meta

        # Reject bold heading words mistakenly closed into a single box by checking interior edge density.
        if 1.6 <= aspect <= 7.5 and 24 <= h <= 65 and w <= 320:
            if style_meta["is_filled"]:
                return ElementType.BUTTON, style_meta
            if self._has_clear_input_interior(crop_bgr):
                return ElementType.TEXT_FIELD, style_meta
            return ElementType.UNKNOWN, style_meta

        if aspect > 3.0 and 22 <= h <= 60:
            if self._has_clear_input_interior(crop_bgr):
                return ElementType.TEXT_FIELD, style_meta
            return ElementType.UNKNOWN, style_meta

        return ElementType.UNKNOWN, style_meta

    @staticmethod
    def _is_closed_toggle_control(crop_bgr: np.ndarray) -> bool:
        """Distinguish closed checkbox/radio outlines from open font glyphs (e.g. 'n', 'U', 'S')."""
        h, w = crop_bgr.shape[:2]
        if h < 14 or w < 14:
            return False
        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        bg_val = float(np.median(gray))
        # Check center is close to background (hollow interior) and all 4 sides contain border strokes.
        center = gray[h // 3 : (2 * h) // 3, w // 3 : (2 * w) // 3]
        if center.size == 0 or abs(float(center.mean()) - bg_val) > 35:
            return False
        top_diff = float(np.max(np.abs(gray[0:3, 3:-3].astype(np.float32) - bg_val)))
        bot_diff = float(np.max(np.abs(gray[-3:, 3:-3].astype(np.float32) - bg_val)))
        left_diff = float(np.max(np.abs(gray[3:-3, 0:3].astype(np.float32) - bg_val)))
        right_diff = float(np.max(np.abs(gray[3:-3, -3:].astype(np.float32) - bg_val)))
        return min(top_diff, bot_diff, left_diff, right_diff) > 25

    @staticmethod
    def _has_clear_input_interior(crop_bgr: np.ndarray) -> bool:
        """Return True if the inner rectangle looks like an input background rather than dense bold heading text."""
        h, w = crop_bgr.shape[:2]
        if h < 14 or w < 30:
            return False
        inner = crop_bgr[4 : h - 4, 4 : w - 4]
        if inner.size == 0:
            return False
        gray = cv2.cvtColor(inner, cv2.COLOR_BGR2GRAY)
        dark_ratio = float((gray < 110).mean())
        return dark_ratio < 0.12

    @staticmethod
    def _estimate_corner_roundness(crop_bgr: np.ndarray) -> float:
        """Compare 3x3 corner patches against center color; larger difference indicates rounded corners."""
        h, w = crop_bgr.shape[:2]
        if h < 12 or w < 12:
            return 0.0
        center_color = crop_bgr[h // 2, w // 2].astype(np.float32)
        corners = [
            crop_bgr[0:3, 0:3].mean(axis=(0, 1)),
            crop_bgr[0:3, w - 3 : w].mean(axis=(0, 1)),
            crop_bgr[h - 3 : h, 0:3].mean(axis=(0, 1)),
            crop_bgr[h - 3 : h, w - 3 : w].mean(axis=(0, 1)),
        ]
        diffs = [float(np.linalg.norm(c - center_color)) for c in corners]
        return min(1.0, (sum(diffs) / 4.0) / 150.0)

    def _deduplicate(
        self, elements: list[UIElement], iou_threshold: float = 0.65
    ) -> list[UIElement]:
        """Remove near-duplicate boxes, preferring semantic widget classes over UNKNOWN."""
        priority = {
            ElementType.BUTTON: 5,
            ElementType.TEXT_FIELD: 5,
            ElementType.RADIO: 4,
            ElementType.CHECKBOX: 4,
            ElementType.CONTAINER: 2,
            ElementType.UNKNOWN: 1,
        }
        sorted_els = sorted(
            elements,
            key=lambda e: (priority.get(e.element_type, 1), e.bbox["w"] * e.bbox["h"]),
            reverse=True,
        )
        kept: list[UIElement] = []
        for cand in sorted_els:
            if any(compute_iou(cand.bbox, prev.bbox) >= iou_threshold for prev in kept):
                continue
            # Do not report small glyph fragments inside a text field or button as standalone radio/checkbox widgets.
            if cand.element_type in {ElementType.RADIO, ElementType.CHECKBOX}:
                inside_control = any(
                    prev.element_type in {ElementType.TEXT_FIELD, ElementType.BUTTON}
                    and bbox_overlap_ratio(cand.bbox, prev.bbox) >= 0.85
                    for prev in kept
                )
                if inside_control:
                    continue
            kept.append(cand)
        return kept
