"""Usability finding schema enforcing the workshop's 5-part Core Rule."""

from typing import Optional
from pydantic import BaseModel, Field
from config import Confidence, Severity


class Finding(BaseModel):
    """Atomic usability finding: claim, evidence, severity, recommendation, confidence."""

    id: str = Field(description="Unique finding identifier, e.g. 'ACC-001'")
    claim: str = Field(description="1. What the usability problem is")
    evidence: str = Field(description="2. Observable measurement or proof")
    evidence_region: Optional[dict[str, int]] = Field(
        default=None,
        description="Bounding box {x, y, w, h} on the screenshot",
    )
    severity: Severity = Field(description="3. Severity: high | medium | low")
    recommendation: str = Field(description="4. Concrete actionable fix")
    confidence: Confidence = Field(
        description="5. Confidence: verified | probable | possible issue"
    )
    category: str = Field(
        default="general",
        description="Problem category used for deduplication & ground-truth matching",
    )
    heuristic: Optional[str] = Field(
        default=None,
        description="Nielsen heuristic name if applicable",
    )
    agent_source: str = Field(description="Agent that originated the finding")
    validation_status: Optional[str] = Field(
        default=None,
        description="Validation Agent outcome",
    )
