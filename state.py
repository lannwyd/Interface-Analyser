"""Shared LangGraph workflow state definition with append-safe reducers for parallel branches."""

import operator
from typing import Annotated, Optional, TypedDict
from models.element import UIElement
from models.finding import Finding


class EvaluationState(TypedDict):
    # Input
    image_path: str
    image_width: int
    image_height: int
    url: Optional[str]

    # 1. Perception output
    elements: list[UIElement]
    ocr_texts: list[dict]

    # 2a. Layout analysis output
    layout_findings: list[Finding]
    grid_info: Optional[dict]

    # 2b. Accessibility output
    accessibility_findings: list[Finding]

    # 3. Heuristic evaluation output
    heuristic_findings: list[Finding]

    # 4. Interaction simulation output
    interaction_findings: list[Finding]
    dom_data: Optional[dict]

    # 5. Recommendation output
    recommendations: list[Finding]

    # 6. Validation output
    validated_findings: list[Finding]

    # Shared metadata (append-safe across parallel nodes)
    errors: Annotated[list[str], operator.add]
    warnings: Annotated[list[str], operator.add]
