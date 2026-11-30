"""LangGraph orchestrator compiling and invoking the 7-agent usability evaluation workflow."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional
from langgraph.graph import END, StateGraph
from agents.accessibility import accessibility_agent
from agents.heuristic import heuristic_agent
from agents.interaction import interaction_agent
from agents.layout import layout_agent
from agents.perception import perception_agent
from agents.recommendation import recommendation_agent
from agents.validation import validation_agent
from browser.page_loader import PageLoader
from state import EvaluationState


def build_graph():
    """Compile the deterministic 7-agent LangGraph StateGraph."""
    graph = StateGraph(EvaluationState)
    graph.add_node("perception", perception_agent)
    graph.add_node("layout", layout_agent)
    graph.add_node("accessibility", accessibility_agent)
    graph.add_node("heuristic", heuristic_agent)
    graph.add_node("interaction", interaction_agent)
    graph.add_node("recommendation", recommendation_agent)
    graph.add_node("validation", validation_agent)

    graph.set_entry_point("perception")
    graph.add_edge("perception", "layout")
    graph.add_edge("perception", "accessibility")
    graph.add_edge("layout", "heuristic")
    graph.add_edge("accessibility", "heuristic")
    graph.add_edge("heuristic", "interaction")
    graph.add_edge("interaction", "recommendation")
    graph.add_edge("recommendation", "validation")
    graph.add_edge("validation", END)
    return graph.compile()


def _run_coro(coro):
    """Execute an async coroutine safely whether or not an event loop is already running."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


async def _run_pipeline_async(
    image_path: Optional[str], url: Optional[str], capture_dir: str
) -> dict:
    resolved_image = image_path
    if not resolved_image and url:
        out_png = Path(capture_dir) / "captured_page.png"
        resolved_image = await PageLoader().capture_screenshot(url, out_png)
    if not resolved_image:
        raise ValueError("Provide either image_path, url, or both.")

    graph = build_graph()
    initial_state: EvaluationState = {
        "image_path": str(resolved_image),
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
    return await graph.ainvoke(initial_state)


def run_evaluation(
    image_path: Optional[str] = None,
    url: Optional[str] = None,
    capture_dir: str = "output/captures",
) -> dict:
    """Synchronous entry point for CLI, Streamlit UI, and automated tests."""
    return _run_coro(_run_pipeline_async(image_path, url, capture_dir))
