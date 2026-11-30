"""Top-level structured usability report schema."""

from typing import Optional
from pydantic import BaseModel, Field
from models.finding import Finding


class ReportMetadata(BaseModel):
    """Execution metadata and summary statistics for a usability evaluation run."""

    run_id: str
    generated_at: str
    image_path: str
    url: Optional[str] = None
    image_dimensions: dict[str, int] = Field(default_factory=dict)
    elements_detected: int = 0
    total_findings: int = 0
    severity_summary: dict[str, int] = Field(default_factory=dict)
    confidence_summary: dict[str, int] = Field(default_factory=dict)


class UsabilityReport(BaseModel):
    """Machine-readable source-of-truth report containing validated findings and warnings."""

    metadata: ReportMetadata
    findings: list[Finding] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
