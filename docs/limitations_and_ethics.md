# Limitations, False Positives, Privacy, Accessibility & Responsible Use

## 1. Technical Limitations
- **Static Screenshot Blindness**: A single screenshot cannot prove whether feedback appears after clicking a button, whether tab order skips controls, or whether validation messages exist dynamically. Whenever dynamic proof is missing, the system explicitly marks findings as **`possible issue`**.
- **Contour vs. Visual Design**: OpenCV edge detection detects rectangular fields and solid buttons reliably, but flat/borderless Material or custom CSS inputs without visible outlines may be missed in screenshot-only mode.
- **OCR Sensitivity**: Tesseract accuracy drops on stylized fonts, dark-mode thin glyphs, or very small labels; OCR warnings are emitted when Tesseract is absent or confidence is low.
- **Pixel Color Sampling**: Anti-aliasing and JPEG compression alter sampled pixel RGB values; screenshot contrast ratios are preliminary indicators until verified via DOM `getComputedStyle()` or design tokens.

## 2. False Positives
- Multi-column layouts may trigger left-margin alignment alerts if column headers and inputs use intentionally indented grids.
- Decorative icons or badge pills near controls may be flagged as small interactive targets (`<44px`) if OpenCV classifies them as clickable buttons.
- Recommendation deduplication and human review keep false positives visible for precision/recall evaluation rather than hiding them silently.

## 3. Privacy & Data Protection
- **100% Local Processing**: No screenshots, DOM snapshots, or user data are transmitted to external LLM APIs or cloud services.
- **Permission Requirement**: Playwright interaction simulation must ONLY be run against local demo pages (`demo/*.html`) or websites you own / have explicit authorization to test.
- **Sensitive Forms**: Before uploading real screenshots into `data/examples/`, redact personal data (student IDs, emails, passwords).

## 4. Accessibility Scope
- Automated checks cover measurable WCAG criteria (contrast ratio, target size, `<html lang>`, programmatic `<label>`, keyboard `tabindex`, small text size), which capture roughly 30–40% of real accessibility barriers.
- Screen-reader ergonomics, cognitive load, and assistive-technology testing still require human evaluation.

## 5. Responsible Use
- Every finding is a **draft hypothesis backed by measurable evidence**, never an automated pass/fail verdict.
- Final severity calibration and design decisions remain with human HCI reviewers.
