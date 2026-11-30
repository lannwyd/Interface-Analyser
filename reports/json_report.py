"""JSON structured usability report builder and serializer (source of truth)."""

import json
from datetime import datetime
from pathlib import Path
from models.report import ReportMetadata, UsabilityReport
from state import EvaluationState


def build_report_model(state: EvaluationState, run_id: str = "run-001") -> UsabilityReport:
    """Assemble a typed UsabilityReport from LangGraph EvaluationState."""
    findings = state.get("validated_findings", [])
    sev_counts = {"high": 0, "medium": 0, "low": 0}
    conf_counts = {"verified": 0, "probable": 0, "possible issue": 0}
    for f in findings:
        sev_key = f.severity.value if hasattr(f.severity, "value") else str(f.severity)
        conf_key = f.confidence.value if hasattr(f.confidence, "value") else str(f.confidence)
        sev_counts[sev_key] = sev_counts.get(sev_key, 0) + 1
        conf_counts[conf_key] = conf_counts.get(conf_key, 0) + 1

    metadata = ReportMetadata(
        run_id=run_id,
        generated_at=datetime.now().isoformat(timespec="seconds"),
        image_path=state.get("image_path", ""),
        url=state.get("url"),
        image_dimensions={
            "width": state.get("image_width", 0),
            "height": state.get("image_height", 0),
        },
        elements_detected=len(state.get("elements", [])),
        total_findings=len(findings),
        severity_summary=sev_counts,
        confidence_summary=conf_counts,
    )
    return UsabilityReport(
        metadata=metadata,
        findings=findings,
        warnings=state.get("warnings", []),
        errors=state.get("errors", []),
    )


def generate_json_report(state: EvaluationState, run_id: str = "run-001") -> dict:
    """Return JSON-serializable report dict with enum values converted to strings."""
    return build_report_model(state, run_id=run_id).model_dump(mode="json")


def save_json_report(report: dict, output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return path
