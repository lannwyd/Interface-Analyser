"""HTML report renderer using Jinja2 templates."""

import base64
from io import BytesIO
from pathlib import Path
from typing import Optional
from jinja2 import Environment, FileSystemLoader
from PIL import Image
from reports.json_report import generate_json_report
from state import EvaluationState

TEMPLATE_DIR = Path(__file__).parent / "templates"


def _encode_image_data_uri(image: Image.Image) -> str:
    buf = BytesIO()
    image.convert("RGB").save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def generate_html_report(
    state: EvaluationState,
    run_id: str = "run-001",
    annotated_image: Optional[Image.Image] = None,
) -> str:
    """Render an evaluation state into a standalone HTML report."""
    report = generate_json_report(state, run_id=run_id)
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=True)
    template = env.get_template("report_template.html")
    image_uri = _encode_image_data_uri(annotated_image) if annotated_image else None
    return template.render(report=report, annotated_image_uri=image_uri)


def save_html_report(html_content: str, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html_content, encoding="utf-8")
    return path
