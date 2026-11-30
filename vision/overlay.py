"""Annotated evidence screenshot renderer using Pillow."""

from PIL import Image, ImageDraw
from models.finding import Finding


class OverlayRenderer:
    """Draws severity-colored bounding boxes and finding ID badges on screenshots."""

    SEVERITY_COLORS = {
        "high": (220, 38, 38),     # Red
        "medium": (234, 88, 12),   # Orange
        "low": (202, 138, 4),      # Amber
    }

    def annotate_findings(self, image: Image.Image, findings: list[Finding]) -> Image.Image:
        annotated = image.convert("RGB").copy()
        draw = ImageDraw.Draw(annotated)
        for f in findings:
            if not f.evidence_region:
                continue
            r = f.evidence_region
            x, y, w, h = r["x"], r["y"], r["w"], r["h"]
            sev_key = f.severity.value if hasattr(f.severity, "value") else str(f.severity)
            color = self.SEVERITY_COLORS.get(sev_key, (100, 116, 139))
            draw.rectangle([x, y, x + w, y + h], outline=color, width=3)

            badge_y = max(0, y - 16)
            badge_w = max(52, len(f.id) * 7 + 8)
            draw.rectangle([x, badge_y, x + badge_w, badge_y + 16], fill=color)
            draw.text((x + 4, badge_y + 2), f.id, fill=(255, 255, 255))
        return annotated
