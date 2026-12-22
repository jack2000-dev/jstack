"""CLI for jstack-report: generate Internal/External RCA & incident reports in Markdown and PDF."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jstack_report.analytics import analyze_telemetry, compute_kpis, load_timeline
from jstack_report.pdf_engine import render_html_to_pdf, render_markdown_to_pdf, verify_pdf
from jstack_report.renderer import (
    DEFAULT_EXTERNAL_SECTIONS,
    DEFAULT_INTERNAL_SECTIONS,
    render_report_html,
    render_report_markdown,
)


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _cmd_generate(args: argparse.Namespace) -> int:
    incident_path = Path(args.incident)
    incident = _load_json(incident_path)

    custom_format: dict[str, Any] | None = None
    if args.template:
        custom_format = _load_json(Path(args.template))

    kpis = compute_kpis(incident)
    timeline = (
        load_timeline(Path(args.timeline), incident_started_at=incident.get("started_at"))
        if args.timeline
        else []
    )
    telemetry = analyze_telemetry(Path(args.telemetry)) if args.telemetry else None

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    incident_id = str(incident.get("incident_id", "incident")).lower().replace(" ", "-")
    audiences = ["internal", "external"] if args.audience == "both" else [args.audience]
    formats = ["md", "pdf"] if args.format == "both" else [args.format]

    generated: list[str] = []
    for audience in audiences:
        markdown = render_report_markdown(
            incident=incident,
            kpis=kpis,
            audience=audience,
            timeline=timeline,
            telemetry=telemetry,
            custom_format=custom_format,
        )
        stem = f"{incident_id}-rca-{audience}"

        if "md" in formats:
            md_path = out_dir / f"{stem}.md"
            md_path.write_text(markdown, encoding="utf-8")
            generated.append(f"MD  {md_path} ({len(markdown)} chars)")

        if "pdf" in formats:
            pdf_path = out_dir / f"{stem}.pdf"
            pdf_cfg = (custom_format or {}).get("pdf") or {}
            title = f"{incident.get('incident_id', 'RCA')} — {incident.get('title', '')}"
            author = (custom_format or {}).get("organization") or incident.get("organization") or "jstack"
            if pdf_cfg.get("style", "google-sre") == "markdown":
                verification = render_markdown_to_pdf(
                    markdown=markdown,
                    output_path=pdf_path,
                    title=title,
                    author=author,
                    pdf_cfg=pdf_cfg,
                )
            else:
                html_doc = render_report_html(
                    incident=incident,
                    kpis=kpis,
                    audience=audience,
                    timeline=timeline,
                    telemetry=telemetry,
                    custom_format=custom_format,
                )
                verification = render_html_to_pdf(
                    html_content=html_doc,
                    output_path=pdf_path,
                    title=title,
                    author=author,
                    pdf_cfg=pdf_cfg,
                )
            generated.append(
                f"PDF {verification.path} ({verification.page_count} pages, "
                f"{verification.size_bytes} bytes, {verification.extracted_chars} chars verified)"
            )

    print("Generated reports:")
    for line in generated:
        print(f"  - {line}")
    return 0


def _cmd_init_format(args: argparse.Namespace) -> int:
    sections = (
        DEFAULT_EXTERNAL_SECTIONS
        if args.audience == "external"
        else DEFAULT_INTERNAL_SECTIONS
    )
    spec: dict[str, Any] = {
        "name": args.name,
        "audience": args.audience,
        "organization": args.organization or "",
        "title_template": "{title} ({incident_id})",
        "severities": [
            {"code": "SEV1", "label": "Critical", "update_cadence_minutes": 15},
            {"code": "SEV2", "label": "High", "update_cadence_minutes": 30},
            {"code": "SEV3", "label": "Medium", "update_cadence_minutes": 120},
            {"code": "SEV4", "label": "Low", "update_cadence_minutes": 1440},
        ],
        "sections": sections,
        "redaction": {
            "strip_internal_ips": True,
            "strip_internal_hostnames": True,
            "strip_stack_traces": True,
            "custom_patterns": [],
        },
        "pdf": {
            "page_size": "letter",
            "margin_pt": 54.0,
            "font_size": 10.5,
        },
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote custom format template to {out_path}")
    return 0


def _cmd_verify_pdf(args: argparse.Namespace) -> int:
    result = verify_pdf(Path(args.pdf))
    print(
        f"Verified {result.path}: {result.page_count} page(s), "
        f"{result.size_bytes} bytes, {result.extracted_chars} extracted chars."
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jstack-report",
        description="Generate Internal/External RCA & incident reports using polars and pdf_oxide.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    gen = sub.add_parser("generate", help="Generate Markdown and/or PDF RCA reports.")
    gen.add_argument("--incident", required=True, help="Path to incident.json")
    gen.add_argument("--timeline", help="Optional path to timeline (.csv, .json, .parquet)")
    gen.add_argument("--telemetry", help="Optional path to telemetry (.csv, .json, .parquet)")
    gen.add_argument("--template", help="Optional path to custom format JSON")
    gen.add_argument("--audience", choices=["internal", "external", "both"], default="both")
    gen.add_argument("--format", choices=["md", "pdf", "both"], default="both")
    gen.add_argument("--out-dir", required=True, help="Output directory for generated reports")
    gen.set_defaults(func=_cmd_generate)

    init_fmt = sub.add_parser("init-format", help="Scaffold a user-designed incident/RCA format JSON.")
    init_fmt.add_argument("--name", required=True, help="Format name (kebab-case)")
    init_fmt.add_argument("--audience", choices=["internal", "external", "both"], default="both")
    init_fmt.add_argument("--organization", default="", help="Optional organization name")
    init_fmt.add_argument("--out", required=True, help="Output path for the custom format JSON")
    init_fmt.set_defaults(func=_cmd_init_format)

    ver = sub.add_parser("verify-pdf", help="Verify a PDF with pdf_oxide.PdfDocument.")
    ver.add_argument("pdf", help="Path to PDF file")
    ver.set_defaults(func=_cmd_verify_pdf)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
