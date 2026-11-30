"""Streamlit UI for uploading screenshots or evaluating the built-in HTML demo pages."""

import json
import tempfile
from datetime import datetime
from pathlib import Path
import streamlit as st
from PIL import UnidentifiedImageError
from orchestrator import run_evaluation
from reports.exporter import save_all_reports
from reports.html_report import generate_html_report
from reports.json_report import generate_json_report
from reports.markdown_report import generate_markdown_report
from vision.image_loader import load_pil_image
from vision.overlay import OverlayRenderer

st.set_page_config(page_title="Agentic Usability Evaluator", layout="wide")

if "last_eval" not in st.session_state:
    st.session_state["last_eval"] = None

st.title("Agentic Usability Evaluator")
st.caption(
    "Deterministic 7-agent usability analyzer (OpenCV + OCR + Playwright + LangGraph + HCI rules)"
)

st.sidebar.header("Evaluation input")
mode = st.sidebar.radio(
    "Source mode",
    ["Upload screenshot", "Built-in university demo form", "Built-in admin dashboard"],
    key="source_mode",
)

uploaded = None
url = ""
if mode == "Upload screenshot":
    uploaded = st.sidebar.file_uploader(
        "Upload UI screenshot",
        type=["png", "jpg", "jpeg", "webp", "heic", "heif"],
        key="screenshot_uploader",
    )
    url = st.sidebar.text_input(
        "Optional live/local URL for Playwright simulation",
        key="optional_url",
    )
elif mode == "Built-in university demo form":
    demo_file = Path("demo/registration_form.html").resolve()
    url = f"file://{demo_file}"
    st.sidebar.info(f"Target: `{demo_file.name}`")
else:
    demo_file = Path("demo/dashboard.html").resolve()
    url = f"file://{demo_file}"
    st.sidebar.info(f"Target: `{demo_file.name}`")

run_clicked = st.sidebar.button(
    "Run evaluation",
    type="primary",
    icon=":material/play_arrow:",
    width="stretch",
    key="run_eval_btn",
)

preview_img = None
if mode == "Upload screenshot" and uploaded is not None:
    try:
        preview_img = load_pil_image(uploaded.getvalue())
        st.image(
            preview_img,
            caption=f"Uploaded screenshot ({uploaded.name})",
            alt="Uploaded graphical user interface screenshot for usability evaluation",
            width="stretch",
        )
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        st.error(
            f"Unsupported or corrupted image file '{uploaded.name}': {exc}",
            title="Unable to decode image",
        )

if run_clicked:
    if mode == "Upload screenshot" and uploaded is None and not url.strip():
        st.error("Please upload a screenshot or provide a URL.", title="Input required")
    elif mode == "Upload screenshot" and uploaded is not None and preview_img is None:
        st.error("Fix the invalid image file before running evaluation.", title="Invalid image")
    else:
        run_id = datetime.now().strftime("run-%Y%m%d-%H%M%S")
        with st.spinner("Running 7-agent usability pipeline..."):
            tmp_path = None
            if preview_img is not None:
                with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                    preview_img.save(tmp.name, format="PNG")
                    tmp_path = tmp.name

            result = run_evaluation(
                image_path=tmp_path,
                url=url.strip() or None,
                capture_dir=f"output/{run_id}",
            )
            save_all_reports(result, output_dir="output", run_id=run_id)
            report = generate_json_report(result, run_id=run_id)
            md_text = generate_markdown_report(result, run_id=run_id)

            src_img = None
            annotated_img = None
            img_file = result.get("image_path")
            if img_file and Path(img_file).exists():
                src_img = load_pil_image(img_file)
                annotated_img = OverlayRenderer().annotate_findings(
                    src_img, result["validated_findings"]
                )
            html_text = generate_html_report(result, run_id=run_id, annotated_image=annotated_img)

            st.session_state["last_eval"] = {
                "run_id": run_id,
                "result": result,
                "report": report,
                "md_text": md_text,
                "html_text": html_text,
                "src_img": src_img,
                "annotated_img": annotated_img,
            }

eval_data = st.session_state.get("last_eval")
if eval_data is not None:
    run_id = eval_data["run_id"]
    result = eval_data["result"]
    report = eval_data["report"]
    md_text = eval_data["md_text"]
    html_text = eval_data["html_text"]
    src_img = eval_data["src_img"]
    annotated_img = eval_data["annotated_img"]

    st.success(f"Evaluation complete! Saved artifacts to `output/{run_id}/`.")

    sev = report["metadata"]["severity_summary"]
    conf = report["metadata"]["confidence_summary"]
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total findings", report["metadata"]["total_findings"])
    c2.metric("High", sev.get("high", 0))
    c3.metric("Medium", sev.get("medium", 0))
    c4.metric("Low", sev.get("low", 0))
    c5.metric("Possible issues", conf.get("possible issue", 0))

    if src_img is not None and annotated_img is not None:
        col_a, col_b = st.columns(2)
        col_a.image(
            src_img,
            caption="Original screenshot",
            alt="Original uploaded interface screenshot",
            width="stretch",
        )
        col_b.image(
            annotated_img,
            caption="Annotated evidence",
            alt="Interface screenshot annotated with severity-colored usability finding boxes",
            width="stretch",
        )

    st.subheader("Validated findings")
    selected_sevs = st.pills(
        "Filter by severity",
        ["high", "medium", "low"],
        selection_mode="multi",
        default=["high", "medium", "low"],
        key="severity_filter",
    )
    active_sevs = set(selected_sevs or [])
    for f in result["validated_findings"]:
        sev_val = f.severity.value if hasattr(f.severity, "value") else str(f.severity)
        conf_val = f.confidence.value if hasattr(f.confidence, "value") else str(f.confidence)
        if sev_val not in active_sevs:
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

    with st.container(horizontal=True):
        st.download_button(
            "Download JSON",
            json.dumps(report, indent=2),
            f"{run_id}_report.json",
            "application/json",
            icon=":material/download:",
        )
        st.download_button(
            "Download HTML",
            html_text,
            f"{run_id}_report.html",
            "text/html",
            icon=":material/download:",
        )
        st.download_button(
            "Download Markdown",
            md_text,
            f"{run_id}_report.md",
            "text/markdown",
            icon=":material/download:",
        )
