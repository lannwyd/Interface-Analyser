"""Unified exporter writing JSON, HTML, Markdown, and annotated PNG artifacts for a run."""

from pathlib import Path
from PIL import Image
from reports.html_report import generate_html_report, save_html_report
from reports.json_report import generate_json_report, save_json_report
from reports.markdown_report import generate_markdown_report, save_markdown_report
from state import EvaluationState
from vision.overlay import OverlayRenderer


def save_all_reports(
    state: EvaluationState,
    output_dir: str | Path = "output",
    run_id: str = "run-001",
) -> dict[str, Path]:
    """Export report.json, report.html, report.md, and annotated.png into output_dir/run_id/."""
    run_dir = Path(output_dir) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    annotated_img: Image.Image | None = None
    image_path = state.get("image_path")
    annotated_path = run_dir / "annotated.png"
    if image_path and Path(image_path).exists():
        with Image.open(image_path) as src:
            annotated_img = OverlayRenderer().annotate_findings(
                src, state.get("validated_findings", [])
            )
            annotated_img.save(annotated_path)

    report_dict = generate_json_report(state, run_id=run_id)
    json_path = save_json_report(report_dict, run_dir / "report.json")
    html_path = save_html_report(
        generate_html_report(state, run_id=run_id, annotated_image=annotated_img),
        run_dir / "report.html",
    )
    md_path = save_markdown_report(
        generate_markdown_report(state, run_id=run_id),
        run_dir / "report.md",
    )

    outputs = {"json": json_path, "html": html_path, "markdown": md_path}
    if annotated_img is not None:
        outputs["annotated"] = annotated_path
    return outputs
