# Agentic Architecture — Inputs, Outputs & Hand-offs

The pipeline is compiled as a deterministic **LangGraph `StateGraph`** over a single shared `EvaluationState` (`state.py`).

```
Input (Screenshot / URL)
  │
  ▼
[1] Interface Perception Agent ──────────────────────┐
  │                                                  │
  ▼                                                  ▼
[2a] Layout Analysis Agent            [2b] Accessibility Agent
  │                                                  │
  └──────────────────────────┬───────────────────────┘
                             ▼
                [3] Heuristic Evaluation Agent
                             │
                             ▼
                [4] Interaction Simulation Agent (Playwright, if URL provided)
                             │
                             ▼
                [5] Recommendation Agent (Deduplicate, Sort, Assign IDs)
                             │
                             ▼
                [6] Validation Agent (5-Part Core Rule + "possible issue")
                             │
                             ▼
             Final Reports (JSON, HTML, Markdown, Annotated PNG)
```

## Agent Input / Output Contract

| # | Agent Module | Reads from `EvaluationState` | Writes to `EvaluationState` | Responsibility |
|---|---|---|---|---|
| 1 | `agents/perception.py` | `image_path` | `elements`, `ocr_texts`, `image_width`, `image_height`, `warnings`, `errors` | OpenCV contour detection, IoU deduplication, Tesseract line OCR, label/heading promotion, RGB fg/bg sampling |
| 2a | `agents/layout.py` | `elements` | `layout_findings`, `grid_info` | Left-margin grid alignment clustering, vertical gap grouping variance, flat-form section checks, heading hierarchy |
| 2b | `agents/accessibility.py` | `elements` | `accessibility_findings` | WCAG 2.1 contrast screening (marked `possible issue` for compressed screenshot crops), `<44px` target sizing, `<11px` small text detection |
| 3 | `agents/heuristic.py` | `elements`, `ocr_texts`, `url` | `heuristic_findings` | Nielsen H1–H10 rules (status feedback, exit/cancel control, required markers, visual clutter, header nav spacing), button consistency, field label proximity & clarity |
| 4 | `agents/interaction.py` | `url` | `interaction_findings`, `dom_data`, `warnings`, `errors` | Headless Chromium DOM inspection (`lang`, `<label>` association, `tabindex`, CSS computed contrast, DOM target sizes) & form submission task simulation |
| 5 | `agents/recommendation.py` | `layout_findings`, `accessibility_findings`, `heuristic_findings`, `interaction_findings` | `recommendations` | Cross-agent category + IoU deduplication (preferring `verified` DOM findings over `possible issue` screenshot estimates), severity/confidence sorting, ID numbering |
| 6 | `agents/validation.py` | `recommendations` | `validated_findings` | Enforces 5-part Core Rule (`claim`, `evidence`, `severity`, `recommendation`, `confidence`) and prepends `"Possible issue:"` when confidence is `possible issue` |
