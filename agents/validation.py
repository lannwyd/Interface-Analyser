"""Validation Agent: enforces the 5-part Core Rule and marks speculative findings clearly."""

from config import Confidence
from models.finding import Finding
from state import EvaluationState


def validation_agent(state: EvaluationState) -> dict:
    """Check every finding for claim, evidence, severity, recommendation, and confidence/verification status."""
    validated: list[Finding] = []
    for raw in state.get("recommendations", []):
        f = raw.model_copy()
        missing: list[str] = []
        if not f.claim or not f.claim.strip():
            missing.append("claim")
        if not f.evidence or not f.evidence.strip():
            missing.append("evidence")
        if not f.recommendation or not f.recommendation.strip():
            missing.append("recommendation")
        if not f.severity:
            missing.append("severity")
        if not f.confidence:
            missing.append("confidence")

        if missing:
            f.validation_status = f"incomplete (missing: {', '.join(missing)})"
        elif f.confidence == Confidence.POSSIBLE:
            if "possible issue" not in f.claim.lower():
                f.claim = f"Possible issue: {f.claim}"
            f.validation_status = "possible issue — requires verification"
        else:
            f.validation_status = "validated"

        validated.append(f)

    return {"validated_findings": validated}
