"""Tesseract OCR wrapper grouping words into coherent UI text lines with confidence."""

import shutil
import cv2
import numpy as np
import pytesseract
from PIL import Image


class OCREngine:
    """Extracts line-level text regions and flags missing OCR runtime cleanly."""

    def __init__(self, confidence_threshold: int = 55):
        self.confidence_threshold = confidence_threshold
        self.last_warning: str | None = None

    @staticmethod
    def is_available() -> bool:
        return shutil.which("tesseract") is not None

    def extract_text_regions(self, image_bgr: np.ndarray) -> list[dict]:
        """Extract grouped text lines with bounding boxes and mean OCR confidence."""
        self.last_warning = None
        if image_bgr is None or image_bgr.size == 0:
            return []

        if not self.is_available():
            self.last_warning = (
                "Tesseract OCR binary not found on PATH; OCR text extraction was skipped. "
                "Install it with `sudo apt install tesseract-ocr`."
            )
            return []

        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        try:
            data = pytesseract.image_to_data(
                Image.fromarray(rgb), output_type=pytesseract.Output.DICT
            )
        except Exception as exc:
            self.last_warning = f"Tesseract OCR failed ({exc}); continuing with contour-only perception."
            return []

        lines: dict[tuple[int, int, int], list[dict]] = {}
        n = len(data.get("text", []))
        for i in range(n):
            raw_text = (data["text"][i] or "").strip()
            try:
                conf = float(data["conf"][i])
            except (ValueError, TypeError):
                conf = -1.0
            if not raw_text or conf < self.confidence_threshold:
                continue
            key = (
                int(data["block_num"][i]),
                int(data["par_num"][i]),
                int(data["line_num"][i]),
            )
            lines.setdefault(key, []).append(
                {
                    "text": raw_text,
                    "x": int(data["left"][i]),
                    "y": int(data["top"][i]),
                    "w": int(data["width"][i]),
                    "h": int(data["height"][i]),
                    "conf": conf,
                }
            )

        results: list[dict] = []
        for words in lines.values():
            x1 = min(w["x"] for w in words)
            y1 = min(w["y"] for w in words)
            x2 = max(w["x"] + w["w"] for w in words)
            y2 = max(w["y"] + w["h"] for w in words)
            results.append(
                {
                    "text": " ".join(w["text"] for w in words),
                    "bbox": {"x": x1, "y": y1, "w": max(1, x2 - x1), "h": max(1, y2 - y1)},
                    "confidence": round(sum(w["conf"] for w in words) / len(words), 1),
                    "word_count": len(words),
                }
            )
        return results
