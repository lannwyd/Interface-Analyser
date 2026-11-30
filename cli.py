"""Command-line entry point supporting screenshot, URL, or built-in demo evaluation."""

import argparse
from datetime import datetime
from pathlib import Path
from orchestrator import run_evaluation
from reports.exporter import save_all_reports


def main():
    parser = argparse.ArgumentParser(
        description="Agentic AI Usability Evaluator CLI (--image, --url, or --demo)"
    )
    parser.add_argument(
        "--image",
        "-i",
        help="Path to UI screenshot (PNG/JPG). Optional if --url or --demo is passed.",
    )
    parser.add_argument(
        "--url",
        "-u",
        help="Optional live or file:// URL for Playwright interaction simulation.",
    )
    parser.add_argument(
        "--demo",
        choices=["registration", "dashboard"],
        nargs="?",
        const="registration",
        help="Run against a built-in demo HTML page (default: registration).",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        default="output",
        help="Root output directory for generated report bundles (default: output).",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="Custom run identifier (defaults to timestamp).",
    )
    args = parser.parse_args()

    url = args.url
    if args.demo:
        demo_map = {
            "registration": Path("demo/registration_form.html").resolve(),
            "dashboard": Path("demo/dashboard.html").resolve(),
        }
        url = f"file://{demo_map[args.demo]}"

    if not args.image and not url:
        parser.error("Provide at least one of --image, --url, or --demo.")

    run_id = args.run_id or datetime.now().strftime("run-%Y%m%d-%H%M%S")
    result = run_evaluation(
        image_path=args.image,
        url=url,
        capture_dir=str(Path(args.output_dir) / run_id),
    )
    saved = save_all_reports(result, output_dir=args.output_dir, run_id=run_id)

    findings = result.get("validated_findings", [])
    print(f"\nEvaluation complete ({run_id}) — {len(findings)} findings validated:")
    for f in findings:
        sev = f.severity.value if hasattr(f.severity, "value") else str(f.severity)
        conf = f.confidence.value if hasattr(f.confidence, "value") else str(f.confidence)
        print(f"  - [{sev.upper():6s}] {f.id}: {f.claim} ({conf})")
    print("\nArtifacts saved:")
    for kind, path in saved.items():
        print(f"  {kind}: {path}")


if __name__ == "__main__":
    main()
