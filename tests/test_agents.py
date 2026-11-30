"""Unit tests for all 7 specialist agents and Core Rule enforcement."""

import asyncio
from agents.accessibility import accessibility_agent
from agents.heuristic import heuristic_agent
from agents.interaction import interaction_agent
from agents.layout import layout_agent
from agents.perception import perception_agent
from agents.recommendation import recommendation_agent
from agents.validation import validation_agent
from config import Confidence, Severity
from models.finding import Finding


def _base_state(image_path: str = "", url: str | None = None) -> dict:
    return {
        "image_path": image_path,
        "image_width": 0,
        "image_height": 0,
        "url": url,
        "elements": [],
        "ocr_texts": [],
        "layout_findings": [],
        "grid_info": None,
        "accessibility_findings": [],
        "heuristic_findings": [],
        "interaction_findings": [],
        "dom_data": None,
        "recommendations": [],
        "validated_findings": [],
        "errors": [],
        "warnings": [],
    }


def test_perception_handles_missing_image():
    out = perception_agent(_base_state(image_path="/nonexistent/missing.png"))
    assert out["elements"] == []
    assert len(out["errors"]) == 1


def test_layout_accessibility_heuristic_agents(sample_elements):
    state = _base_state()
    state["elements"] = sample_elements
    lay = layout_agent(state)
    acc = accessibility_agent(state)
    heu = heuristic_agent(state)
    assert isinstance(lay["layout_findings"], list)
    assert isinstance(acc["accessibility_findings"], list)
    assert len(heu["heuristic_findings"]) >= 1


def test_interaction_agent_skips_when_no_url():
    out = asyncio.run(interaction_agent(_base_state(url=None)))
    assert out["interaction_findings"] == []
    assert "skipped" in out["warnings"][0].lower()


def test_recommendation_deduplicates_and_prefers_verified(sample_finding):
    possible_dup = sample_finding.model_copy(
        update={
            "id": "ACC-POSSIBLE",
            "confidence": Confidence.POSSIBLE,
            "agent_source": "accessibility",
        }
    )
    state = _base_state()
    state["accessibility_findings"] = [possible_dup]
    state["interaction_findings"] = [
        sample_finding.model_copy(update={"agent_source": "interaction"})
    ]
    out = recommendation_agent(state)
    assert len(out["recommendations"]) == 1
    assert out["recommendations"][0].confidence == Confidence.VERIFIED


def test_validation_enforces_possible_issue_prefix(sample_finding):
    speculative = sample_finding.model_copy(
        update={"claim": "Navigation may be confusing", "confidence": Confidence.POSSIBLE}
    )
    incomplete = Finding(
        id="BAD-1",
        claim="Empty evidence test",
        evidence="",
        severity=Severity.LOW,
        recommendation="Fix it",
        confidence=Confidence.PROBABLE,
        agent_source="layout",
    )
    state = _base_state()
    state["recommendations"] = [speculative, incomplete]
    out = validation_agent(state)
    v = out["validated_findings"]
    assert v[0].claim.startswith("Possible issue:")
    assert "requires verification" in v[0].validation_status
    assert "incomplete" in v[1].validation_status


def test_recommendation_reconciles_dom_ground_truth(sample_finding):
    req = sample_finding.model_copy(
        update={"id": "H-REQ", "category": "missing_required_indicator", "agent_source": "heuristic"}
    )
    fb = sample_finding.model_copy(
        update={"id": "H-FB", "category": "missing_feedback", "agent_source": "heuristic"}
    )
    grp = sample_finding.model_copy(
        update={"id": "L-GRP", "category": "poor_grouping", "agent_source": "layout"}
    )
    state = _base_state()
    state["heuristic_findings"] = [req, fb]
    state["layout_findings"] = [grp]
    state["dom_data"] = {
        "input_count": 1,
        "table_count": 1,
        "has_required_markers": True,
        "has_visible_feedback": True,
    }
    out = recommendation_agent(state)
    assert out["recommendations"] == []
