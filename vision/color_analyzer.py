"""RGB color extraction and WCAG 2.1 contrast calculation utilities."""

import cv2
import numpy as np


class ColorAnalyzer:
    """Samples foreground/background RGB pairs and computes WCAG 2.1 contrast."""

    @staticmethod
    def bgr_to_rgb(region_bgr: np.ndarray) -> np.ndarray:
        """Convert an OpenCV BGR/BGRA/grayscale array into RGB."""
        if region_bgr.ndim == 2:
            return cv2.cvtColor(region_bgr, cv2.COLOR_GRAY2RGB)
        if region_bgr.shape[2] == 4:
            return cv2.cvtColor(region_bgr, cv2.COLOR_BGRA2RGB)
        return cv2.cvtColor(region_bgr, cv2.COLOR_BGR2RGB)

    @staticmethod
    def extract_fg_bg_colors(region_bgr: np.ndarray, k: int = 2) -> dict[str, tuple[int, int, int]]:
        """Return {foreground: (R,G,B), background: (R,G,B)} from a BGR crop."""
        if region_bgr is None or region_bgr.size == 0:
            return {"foreground": (0, 0, 0), "background": (255, 255, 255)}

        region_rgb = ColorAnalyzer.bgr_to_rgb(region_bgr)
        pixels = region_rgb.reshape(-1, 3)
        if len(pixels) == 0:
            return {"foreground": (0, 0, 0), "background": (255, 255, 255)}

        unique_count = len(np.unique(pixels, axis=0))
        if unique_count < 2 or len(pixels) < k:
            c = tuple(int(v) for v in np.median(pixels, axis=0))
            return {"foreground": c, "background": c}

        actual_k = min(k, unique_count, len(pixels))
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 15, 1.0)
        _, labels, centers = cv2.kmeans(
            pixels.astype(np.float32), actual_k, None, criteria, 3, cv2.KMEANS_PP_CENTERS
        )
        counts = np.bincount(labels.flatten(), minlength=actual_k)
        # Majority cluster represents background; most contrasting other cluster represents foreground.
        bg_idx = int(np.argmax(counts))
        bg_color = tuple(int(round(v)) for v in centers[bg_idx])

        best_fg = bg_color
        best_ratio = -1.0
        for idx, center in enumerate(centers):
            if idx == bg_idx:
                continue
            cand = tuple(int(round(v)) for v in center)
            ratio = ColorAnalyzer.contrast_ratio(cand, bg_color)
            if ratio > best_ratio:
                best_ratio = ratio
                best_fg = cand

        return {"foreground": best_fg, "background": bg_color}

    @staticmethod
    def relative_luminance(rgb: tuple[int, int, int]) -> float:
        """WCAG 2.1 relative luminance for an (R, G, B) tuple in [0, 255]."""

        def linearize(channel: int) -> float:
            c = channel / 255.0
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        r, g, b = rgb
        return 0.2126 * linearize(r) + 0.7152 * linearize(g) + 0.0722 * linearize(b)

    @staticmethod
    def contrast_ratio(color1: tuple[int, int, int], color2: tuple[int, int, int]) -> float:
        """WCAG 2.1 contrast ratio in [1.0, 21.0]."""
        l1 = ColorAnalyzer.relative_luminance(color1)
        l2 = ColorAnalyzer.relative_luminance(color2)
        lighter, darker = max(l1, l2), min(l1, l2)
        return (lighter + 0.05) / (darker + 0.05)
