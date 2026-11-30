"""Interaction Simulation Agent: runs Playwright DOM inspection & task simulation when URL is given."""

from browser.dom_analyzer import DOMAnalyzer
from browser.page_loader import PageLoader
from browser.task_runner import TaskRunner
from state import EvaluationState


async def interaction_agent(state: EvaluationState) -> dict:
    """Run Playwright DOM & task checks strictly when a URL is explicitly provided."""
    url = state.get("url")
    if not url:
        return {
            "interaction_findings": [],
            "dom_data": None,
            "warnings": ["No URL provided — interaction simulation skipped (static screenshot mode)."],
        }

    loader = PageLoader()
    try:
        async with loader.open_page(url) as page:
            dom_summary = await loader.extract_dom_summary(page)
            dom_findings = await DOMAnalyzer().analyze(page)
            task_findings = await TaskRunner().run_predefined_tasks(page)
            return {
                "interaction_findings": dom_findings + task_findings,
                "dom_data": dom_summary,
            }
    except Exception as exc:
        return {
            "interaction_findings": [],
            "dom_data": None,
            "errors": [f"Interaction agent failed for URL '{url}': {exc}"],
        }
