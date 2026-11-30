"""Markdown report generator for readable documentation and review."""

from pathlib import Path
from reports.json_report import generate_json_report
from state import EvaluationState


def generate_markdown_report(state: EvaluationState, run_id: str = "run-001") -> str:
    """Render EvaluationState findings into a structured Markdown usability report."""
    report = generate_json_report(state, run_id=run_id)
    meta = report["metadata"]
    sev = meta["severity_summary"]

    lines = [
        f"# Usability Evaluation Report (`{meta['run_id']}`)",
        "",
        f"- **Generated at:** {meta['generated_at']}",
        f"- **Screenshot:** `{meta['image_path']}`",
        f"- **URL:** {meta['url'] or 'N/A (static screenshot mode)'}",
        f"- **Elements detected:** {meta['elements_detected']}",
        f"- **Findings summary:** {meta['total_findings']} total "
        f"(High: {sev.get('high', 0)}, Medium: {sev.get('medium', 0)}, Low: {sev.get('low', 0)})",
        "",
        "## Findings",
        "",
    ]

    if not report["findings"]:
        lines.append("No usability issues detected.")
    else:
        for f in report["findings"]:
            lines.extend(
                [
                    f"### [{f['id']}] {f['claim']}",
                    f"- **Severity:** `{f['severity']}`",
                    f"- **Confidence:** `{f['confidence']}` ({f.get('validation_status', '')})",
                    f"- **Agent:** `{f['agent_source']}`"
                    + (f" | **Heuristic:** {f['heuristic']}" if f.get("heuristic") else ""),
                    f"- **Evidence:** {f['evidence']}",
                    f"- **Recommendation:** {f['recommendation']}",
                    "",
                ]
            )

    if report["warnings"]:
        lines.extend(["## Warnings", ""])
        lines.extend([f"- {w}" for w in report["warnings"]])
        lines.append("")

    if report["errors"]:
        lines.extend(["## Errors", ""])
        lines.extend([f"- {e}" for e in report["errors"]])
        lines.append("")

    lines.append(
        "> *Draft findings require human confirmation; screenshot-only evidence has limitations.*"
    )
    return "\n".join(lines)


def save_markdown_report(md_content: str, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(md_content, encoding="utf-8")
    return path
