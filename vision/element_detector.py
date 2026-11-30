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
        fill_rgb = self._sample_button_fill_rgb(crop_bgr)
        corner_roundness = self._estimate_corner_roundness(crop_bgr, fill_rgb)
        border_filled = self._has_filled_border_ring(crop_bgr)

        style_meta = {
            "is_filled": border_filled,
            "fill_rgb": fill_rgb,
            "brightness": round(brightness, 1),
            "saturation": round(saturation, 1),
            "corner_roundness": round(corner_roundness, 2),
            "aspect_ratio": round(aspect, 2),
        }

        if 16 <= w <= 34 and 16 <= h <= 34 and 0.8 <= aspect <= 1.25:
            if self._is_closed_toggle_control(crop_bgr):
                return (
                    ElementType.RADIO if corner_roundness > 0.25 else ElementType.CHECKBOX
                ), style_meta
            return ElementType.UNKNOWN, style_meta

        # Small filled pill switches (e.g. 44x24px toggles) are not full action buttons.
        if style_meta["is_filled"] and w <= 62 and h <= 30 and 1.4 <= aspect <= 2.6 and corner_roundness >= 0.30:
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
    def _sample_button_fill_rgb(crop_bgr: np.ndarray) -> tuple[int, int, int]:
        """Sample median RGB along inner horizontal edge strips (avoiding center label text)."""
        h, w = crop_bgr.shape[:2]
        if h < 10 or w < 10:
            rgb = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)
            med = np.median(rgb.reshape(-1, 3), axis=0)
            return tuple(int(round(v)) for v in med)
        strip = np.vstack(
            [
                crop_bgr[2 : max(3, h // 5), 4 : max(5, w - 4)].reshape(-1, 3),
                crop_bgr[min(h - 3, (4 * h) // 5) : h - 2, 4 : max(5, w - 4)].reshape(-1, 3),
            ]
        )
        med_bgr = np.median(strip, axis=0)
        return (int(round(med_bgr[2])), int(round(med_bgr[1])), int(round(med_bgr[0])))

    @staticmethod
    def _has_filled_border_ring(crop_bgr: np.ndarray) -> bool:
        """True if outer edge strip has a solid colored/dark button fill rather than white page background."""
        h, w = crop_bgr.shape[:2]
        if h < 12 or w < 20:
            return False
        ring = np.vstack(
            [
                crop_bgr[1:4, 4 : w - 4].reshape(-1, 3),
                crop_bgr[h - 4 : h - 1, 4 : w - 4].reshape(-1, 3),
            ]
        )
        if ring.size == 0:
            return False
        # Require a non-white majority along the top/bottom inset bands (eliminates black text on white).
        white_ratio = float((ring.min(axis=1) > 220).mean())
        return white_ratio < 0.35

    @staticmethod
    def _is_closed_toggle_control(crop_bgr: np.ndarray) -> bool:
        """Distinguish closed checkbox/radio outlines from open font glyphs (e.g. 'n', 'U', 'S')."""
        h, w = crop_bgr.shape[:2]
        if h < 14 or w < 14:
            return False
        gray = cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2GRAY)
        bg_val = float(np.median(gray))
        center = gray[h // 3 : (2 * h) // 3, w // 3 : (2 * w) // 3]
        if center.size == 0 or abs(float(center.mean()) - bg_val) > 30:
            return False
        top_mean = float(np.mean(np.abs(gray[0:3, 3:-3].astype(np.float32) - bg_val)))
        bot_mean = float(np.mean(np.abs(gray[-3:, 3:-3].astype(np.float32) - bg_val)))
        left_mean = float(np.mean(np.abs(gray[3:-3, 0:3].astype(np.float32) - bg_val)))
        right_mean = float(np.mean(np.abs(gray[3:-3, -3:].astype(np.float32) - bg_val)))
        return min(top_mean, bot_mean, left_mean, right_mean) > 16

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
    def _estimate_corner_roundness(
        crop_bgr: np.ndarray, fill_rgb: tuple[int, int, int]
    ) -> float:
        """Compare 3x3 corner patches against sampled button fill color; higher means pill/rounded corners."""
        h, w = crop_bgr.shape[:2]
        if h < 12 or w < 12:
            return 0.0
        fill_bgr = np.array([fill_rgb[2], fill_rgb[1], fill_rgb[0]], dtype=np.float32)
        corners = [
            crop_bgr[0:3, 0:3].mean(axis=(0, 1)),
            crop_bgr[0:3, w - 3 : w].mean(axis=(0, 1)),
            crop_bgr[h - 3 : h, 0:3].mean(axis=(0, 1)),
            crop_bgr[h - 3 : h, w - 3 : w].mean(axis=(0, 1)),
        ]
        diffs = [float(np.linalg.norm(c - fill_bgr)) for c in corners]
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
