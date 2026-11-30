"""Streamlit UI for uploading screenshots or evaluating the built-in HTML demo pages."""

import json
import tempfile
from datetime import datetime
from pathlib import Path
import streamlit as st
from PIL import Image
from orchestrator import run_evaluation
from reports.exporter import save_all_reports
from reports.html_report import generate_html_report
from reports.json_report import generate_json_report
from reports.markdown_report import generate_markdown_report
from vision.overlay import OverlayRenderer

st.set_page_config(page_title="Agentic Usability Evaluator", layout="wide")
st.title("Agentic Usability Evaluator")
st.caption(
    "Deterministic 7-agent usability analyzer (OpenCV + OCR + Playwright + LangGraph + HCI rules)"
)

st.sidebar.header("Evaluation Input")
mode = st.sidebar.radio(
    "Source Mode",
    ["Upload Screenshot", "Built-in University Demo Form", "Built-in Admin Dashboard"],
)

uploaded = None
url = ""
if mode == "Upload Screenshot":
    uploaded = st.sidebar.file_uploader("Upload UI screenshot", type=["png", "jpg", "jpeg"])
    url = st.sidebar.text_input("Optional live/local URL for Playwright simulation")
elif mode == "Built-in University Demo Form":
    demo_file = Path("demo/registration_form.html").resolve()
    url = f"file://{demo_file}"
    st.sidebar.info(f"Target: `{demo_file.name}`")
else:
    demo_file = Path("demo/dashboard.html").resolve()
    url = f"file://{demo_file}"
    st.sidebar.info(f"Target: `{demo_file.name}`")

run_clicked = st.sidebar.button("Run Evaluation", type="primary")

if mode == "Upload Screenshot" and uploaded:
    preview_img = Image.open(uploaded)
    st.image(preview_img, caption="Uploaded Screenshot", use_container_width=True)

if run_clicked:
    if mode == "Upload Screenshot" and not uploaded and not url.strip():
        st.error("Please upload a screenshot or provide a URL.")
    else:
        run_id = datetime.now().strftime("run-%Y%m%d-%H%M%S")
        with st.spinner("Running 7-agent usability pipeline..."):
            tmp_path = None
            if uploaded is not None:
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    Image.open(uploaded).save(tmp.name)
                    tmp_path = tmp.name

            result = run_evaluation(
                image_path=tmp_path,
                url=url.strip() or None,
                capture_dir=f"output/{run_id}",
            )
            saved_paths = save_all_reports(result, output_dir="output", run_id=run_id)
            report = generate_json_report(result, run_id=run_id)
            md_text = generate_markdown_report(result, run_id=run_id)

        st.success(f"Evaluation complete! Saved artifacts to `output/{run_id}/`.")

        sev = report["metadata"]["severity_summary"]
        conf = report["metadata"]["confidence_summary"]
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Total Findings", report["metadata"]["total_findings"])
        c2.metric("High", sev.get("high", 0))
        c3.metric("Medium", sev.get("medium", 0))
        c4.metric("Low", sev.get("low", 0))
        c5.metric("Possible Issues", conf.get("possible issue", 0))

        img_file = result.get("image_path")
        annotated_img = None
        if img_file and Path(img_file).exists():
            src_img = Image.open(img_file)
            annotated_img = OverlayRenderer().annotate_findings(
                src_img, result["validated_findings"]
            )
            col_a, col_b = st.columns(2)
            col_a.image(src_img, caption="Original Screenshot", use_container_width=True)
            col_b.image(annotated_img, caption="Annotated Evidence", use_container_width=True)

        html_text = generate_html_report(result, run_id=run_id, annotated_image=annotated_img)

        st.subheader("Validated Findings")
        selected_sevs = st.multiselect(
            "Filter by severity", ["high", "medium", "low"], default=["high", "medium", "low"]
        )
        for f in result["validated_findings"]:
            sev_val = f.severity.value if hasattr(f.severity, "value") else str(f.severity)
            conf_val = f.confidence.value if hasattr(f.confidence, "value") else str(f.confidence)
            if sev_val not in selected_sevs:
                continue
            badge = {"high": "[HIGH]", "medium": "[MEDIUM]", "low": "[LOW]"}.get(sev_val, "[INFO]")
            with st.expander(f"{badge} [{f.id}] {f.claim}"):
                st.write(f"**Evidence:** {f.evidence}")
                st.write(f"**Severity:** `{sev_val}`")
                st.write(f"**Recommendation:** {f.recommendation}")
                st.write(f"**Confidence:** `{conf_val}` ({f.validation_status})")
                st.write(f"**Agent:** `{f.agent_source}`")
                if f.heuristic:
                    st.write(f"**Heuristic:** {f.heuristic}")

        if result.get("warnings"):
            with st.expander("Warnings"):
                for w in result["warnings"]:
                    st.warning(w)

        dl1, dl2, dl3 = st.columns(3)
        dl1.download_button(
            "Download JSON", json.dumps(report, indent=2), f"{run_id}_report.json", "application/json"
        )
        dl2.download_button("Download HTML", html_text, f"{run_id}_report.html", "text/html")
        dl3.download_button("Download Markdown", md_text, f"{run_id}_report.md", "text/markdown")
