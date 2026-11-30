"""Unified image loader supporting PNG, JPG, WEBP, and HEIC/HEIF (even with .png/.jpg extensions)."""

from io import BytesIO
from pathlib import Path
from typing import BinaryIO, Union
import cv2
import numpy as np
from PIL import Image

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
except ImportError:
    pass


def load_pil_image(source: Union[str, Path, BinaryIO, bytes]) -> Image.Image:
    """Open an image path, bytes, or uploaded stream into an RGB PIL Image."""
    if isinstance(source, (bytes, bytearray)):
        buf = BytesIO(source)
        img = Image.open(buf)
        img.load()
        return img.convert("RGB")

    if hasattr(source, "seek"):
        source.seek(0)
    img = Image.open(source)
    img.load()
    return img.convert("RGB")


def load_bgr_image(image_path: Union[str, Path]) -> np.ndarray | None:
    """Load an image file into an OpenCV BGR ndarray, falling back to Pillow/HEIF if needed."""
    path_str = str(image_path)
    bgr = cv2.imread(path_str)
    if bgr is not None:
        return bgr
    try:
        rgb_img = load_pil_image(path_str)
        return cv2.cvtColor(np.array(rgb_img), cv2.COLOR_RGB2BGR)
    except Exception:
        return None
