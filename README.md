# Agentic AI System for Automatic Usability Evaluation of Graphical Interfaces

A modular, **100% deterministic** Python prototype combining **Computer Vision (OpenCV)**, **OCR (Tesseract)**, **Browser Automation (Playwright)**, **HCI Heuristics**, and **LangGraph** to identify usability and accessibility issues in UI screenshots and web forms.

No paid LLM or external API keys are required.

---

## Core Features

- **7 Coordinated Specialist Agents (`agents/`)**:
  1. **Interface Perception Agent** — OpenCV contour widget detection, Tesseract line OCR, standalone label/heading promotion, RGB color extraction.
  2. **Layout Analysis Agent** — Left-margin alignment clustering, vertical spacing grouping analysis, visual heading hierarchy.
  3. **Accessibility Agent** — WCAG 2.1 contrast screening, `<44px` interactive target sizing, tiny text checks.
  4. **Heuristic Evaluation Agent** — Deterministic Nielsen heuristics (H1–H10), button shape/size consistency, field label proximity & clarity.
  5. **Interaction Simulation Agent** — Headless Chromium Playwright inspection (`<html lang>`, `<label>` linkage, `tabindex`, computed CSS contrast, form submit feedback test).
  6. **Recommendation Agent** — Cross-agent deduplication, severity & confidence prioritization, sequential numbering.
  7. **Validation Agent** — Enforces the **5-part Core Rule** (`claim`, `evidence`, `severity`, `recommendation`, `confidence`) and labels speculative screenshot findings as **`possible issue`**.
- **Built-in Demo HTML Pages (`demo/`)**: Intentionally flawed University Registration Form & Admin Dashboard for testing Playwright + vision end-to-end.
- **Structured Outputs (`reports/`)**: Annotated evidence PNG, machine-readable `report.json`, styled `report.html`, and `report.md`.
- **Streamlit UI (`app.py`) & CLI (`cli.py`)**: Interactive dashboard or command-line batch execution.
- **Evaluation Suite (`evaluation/`)**: Precision, Recall, F1, Cohen's kappa, actionability summary, reproducibility, and zero-API single-VLM baseline comparator.

---

## Installation

### 1. System Prerequisites (Linux / Ubuntu)
```bash
sudo apt update && sudo apt install -y tesseract-ocr
```

### 2. Python Virtual Environment & Dependencies
```bash
cd /home/dali/Documents/vibecoded/IHM
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

---

## Quick Usage

### Streamlit Web Interface
```bash
source venv/bin/activate
streamlit run app.py
```

### Command-Line Interface (CLI)
```bash
# Evaluate the built-in university registration demo HTML (Playwright + Vision)
python cli.py --demo

# Evaluate a user-provided screenshot
python cli.py --image data/examples/your_screenshot.png

# Evaluate a screenshot + local URL together
python cli.py --image data/examples/your_screenshot.png --url http://localhost:8000/form.html
```

Reports are saved to `output/<run-id>/` (`report.json`, `report.html`, `report.md`, `annotated.png`).

---

## Running Tests

```bash
source venv/bin/activate
pytest tests/ -v --cov=. --cov-report=term-missing
```

---

## Documentation

- [Agent Architecture & I/O Contracts](docs/architecture.md)
- [Limitations, False Positives, Privacy & Responsible Use](docs/limitations_and_ethics.md)
- [5–8 Minute Demo Script](docs/demo_script.md)
- [Ground-Truth Checklist Schema](evaluation/ground_truth/README.md)
- [Single-VLM Baseline Prompt](evaluation/baseline_prompt.md)
