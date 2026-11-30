"""Async context-managed Playwright page loader and screenshot helper."""

from contextlib import asynccontextmanager
from pathlib import Path
from playwright.async_api import async_playwright


class PageLoader:
    """Opens a headless Chromium page safely and guarantees teardown on exit."""

    @asynccontextmanager
    async def open_page(self, url: str, viewport: dict[str, int] | None = None):
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(headless=True)
            context = await browser.new_context(viewport=viewport or {"width": 1280, "height": 900})
            page = await context.new_page()
            try:
                await page.goto(url, wait_until="networkidle", timeout=15000)
                yield page
            finally:
                await context.close()
                await browser.close()

    async def extract_dom_summary(self, page) -> dict:
        """Return compact DOM metrics for reporting."""
        return await page.evaluate(
            """() => {
            const inputs = [...document.querySelectorAll('input, select, textarea')];
            const buttons = [...document.querySelectorAll('button, [role="button"]')];
            const links = [...document.querySelectorAll('a')];
            return {
                input_count: inputs.length,
                button_count: buttons.length,
                link_count: links.length,
                title: document.title,
                lang: document.documentElement.lang,
            };
        }"""
        )

    async def capture_screenshot(self, url: str, dest_path: str | Path) -> str:
        """Load a URL and save a full-page PNG screenshot for perception analysis."""
        dest = Path(dest_path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        async with self.open_page(url) as page:
            await page.screenshot(path=str(dest), full_page=True)
        return str(dest)
