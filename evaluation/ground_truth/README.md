# Human Ground-Truth Checklist Schema & Annotation Rubric

Store human expert ground-truth annotations for each example screenshot in `evaluation/ground_truth/<screenshot_stem>.json`.

## Expected JSON Format

```json
{
  "screenshot": "data/examples/01_registration.png",
  "raters": ["Expert_1", "Expert_2"],
  "findings": [
    {
      "id": "GT-001",
      "category": "missing_required_indicator",
      "claim": "Required fields are not clearly marked",
      "evidence": "No '*' marker or legend next to mandatory inputs",
      "evidence_region": null,
      "severity": "high",
      "actionability_rubric_notes": "Must specify adding '*' and legend"
    },
    {
      "id": "GT-002",
      "category": "inconsistent_buttons",
      "claim": "Submit and Cancel buttons use mismatched styles",
      "evidence": "Primary blue rectangle vs secondary rounded teal pill",
      "evidence_region": {"x": 120, "y": 420, "w": 260, "h": 48},
      "severity": "medium"
    }
  ]
}
```

## Matching Rule & Actionability Scale (Slide 15)

- **Matching Rule**: Two findings match if they share the same `category` AND either overlap (`IoU >= 0.3`), have center distance `<= 60px`, or are page-wide (`evidence_region: null`).
- **Actionability Rubric (1–5)**:
  - `1`: Vague complaint with no clear fix.
  - `2`: Identifies area but solution is generic.
  - `3`: Clear issue and reasonable direction.
  - `4`: Specific UI control + actionable concrete change.
  - `5`: Immediately implementable fix referencing exact design/WCAG criteria.
