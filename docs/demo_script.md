# Live Demo Script (5–8 Minutes)

1. **0:00 – 1:00 | Problem & Architecture**:
   - Introduce the 7-agent LangGraph pipeline (`docs/architecture.md`) and Core Rule (claim, evidence, severity, recommendation, confidence/`possible issue`).
2. **1:00 – 2:30 | Built-in Demo Form Inspection**:
   - Open `demo/registration_form.html` in a browser or launch Streamlit (`streamlit run app.py`) and choose **Built-in University Demo Form**.
   - Click **Run Evaluation** and wait for Playwright + OpenCV + OCR + Rule Agents to finish.
3. **2:30 – 4:30 | Evidence & Findings Walkthrough**:
   - Show the side-by-side **Original vs. Annotated Evidence** image with red/orange/amber bounding boxes.
   - Highlight **Verified** DOM findings (`missing lang`, `unlabelled email`, `positive tabindex=99`, `20x20px radio targets`, `no submit feedback`) alongside **Probable / Possible Issue** visual findings (misalignment, flat grouping, inconsistent buttons, missing `*` markers).
4. **4:30 – 6:00 | User Screenshot Mode & Structured Exports**:
   - Upload one of the screenshots from `data/examples/` (without a URL) to demonstrate how the system adapts when Playwright is skipped and marks unconfirmed dynamic issues as `"possible issue"`.
   - Download `report.json` and `report.html` to show machine-readable and human-readable outputs.
5. **6:00 – 7:30 | Validation, Metrics & Limitations**:
   - Briefly show `pytest` pass results, `evaluation/metrics.py` (Precision/Recall/F1/Kappa/Reproducibility), and key limitations/responsible-use principles.
