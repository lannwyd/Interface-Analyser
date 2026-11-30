"""Playwright interaction task runner checking form fill, submission, and visible feedback."""

from config import Confidence, Severity
from models.finding import Finding


class TaskRunner:
    """Simulates standard form/UI interactions to verify feedback and workflow completion."""

    async def run_predefined_tasks(self, page) -> list[Finding]:
        findings: list[Finding] = []
        text_inputs = page.locator("input[type='text'], input[type='email'], input[type='tel']")
        submit_btn = page.locator("button[type='submit'], button.btn-submit, input[type='submit']").first

        if await submit_btn.count() > 0:
            try:
                count = await text_inputs.count()
                for i in range(min(count, 6)):
                    loc = text_inputs.nth(i)
                    if await loc.is_visible():
                        itype = await loc.get_attribute("type") or "text"
                        sample = (
                            "student@university.edu"
                            if itype == "email"
                            else "+2135550101"
                            if itype == "tel"
                            else "Test Value"
                        )
                        await loc.fill(sample, timeout=3000)

                before_text = await page.locator("body").inner_text()
                await submit_btn.click(timeout=3000)
                await page.wait_for_timeout(200)
                after_text = await page.locator("body").inner_text()

                feedback_el = page.locator(".success, .error, [role='alert'], [aria-live]")
                if await feedback_el.count() == 0 and before_text == after_text:
                    findings.append(
                        Finding(
                            id="INT-TASK-FEEDBACK",
                            claim="Submitting the form produces no visible feedback, validation, or confirmation",
                            evidence="Filled form fields and clicked submit button; DOM text and alert regions remained unchanged.",
                            severity=Severity.HIGH,
                            recommendation="Display clear inline validation errors or a visible confirmation message upon submission.",
                            confidence=Confidence.VERIFIED,
                            category="missing_feedback",
                            heuristic="H1: Visibility of system status",
                            agent_source="interaction",
                        )
                    )
            except Exception as exc:
                findings.append(
                    Finding(
                        id="INT-TASK-ERR",
                        claim="Predefined form submission task encountered an interaction error",
                        evidence=f"Playwright execution error: {exc}",
                        severity=Severity.HIGH,
                        recommendation="Ensure form controls are enabled, visible, and properly wired to submit handlers.",
                        confidence=Confidence.VERIFIED,
                        category="interaction_failure",
                        agent_source="interaction",
                    )
                )
        return findings
