# Documented Single-VLM Baseline Prompt (Workshop Section 5)

Use this exact prompt when running the **single vision-language model baseline** on the same screenshots stored in `data/examples/` (either via a free web chat interface or a local open-weight VLM such as Ollama `llava`/`qwen2.5vl`). Save the resulting JSON into a file and pass it to `evaluation/baseline.py`.

## Prompt Template

```text
You are a Human-Computer Interaction (HCI) usability evaluator.
Analyze the attached user interface screenshot carefully.

For every usability or accessibility problem you observe, output a JSON object inside a `"findings"` array using these exact keys:
- "id": short string like "VLM-001"
- "category": one of [
    "low_contrast", "small_target", "small_text", "misalignment",
    "poor_grouping", "weak_hierarchy", "inconsistent_buttons",
    "missing_label", "ambiguous_label", "unclear_placeholder",
    "missing_required_indicator", "missing_feedback", "missing_escape",
    "cramped_navigation", "visual_clutter", "broken_tab_order", "missing_lang",
    "destructive_button_unmarked", "unclear_toggle_state", "color_only_indicator"
  ]
- "claim": concise description of the problem
- "evidence": visible proof from the screenshot (or state clearly if uncertain)
- "evidence_region": {"x": int, "y": int, "w": int, "h": int} or null if page-wide
- "severity": "high" | "medium" | "low"
- "recommendation": concrete fix
- "confidence": "verified" | "probable" | "possible issue"

Rules:
1. Do not invent hidden behavior that cannot be seen in a static screenshot.
2. Mark any unconfirmed runtime/color behavior as "possible issue".
3. Return valid JSON only.
```
