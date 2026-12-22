"""End-to-end tests for jstack-report (polars analytics, sanitization, custom formats, and pdf_oxide PDFs)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jstack_report.analytics import analyze_telemetry, compute_kpis, load_timeline
from jstack_report.cli import main
from jstack_report.pdf_engine import render_html_to_pdf, render_markdown_to_pdf, verify_pdf
from jstack_report.renderer import render_report_html, render_report_markdown
from jstack_report.sanitize import sanitize_for_external

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def test_polars_kpis_and_telemetry() -> None:
    incident = json.loads((EXAMPLES_DIR / "incident.json").read_text(encoding="utf-8"))
    kpis = compute_kpis(incident)
    assert kpis.ttd_min == 2.5
    assert kpis.ttm_min == 20.5
    assert kpis.ttr_min == 34.5
    assert kpis.total_duration_min == 37.0

    telemetry = analyze_telemetry(EXAMPLES_DIR / "telemetry.csv")
    assert telemetry.total_samples == 10
    assert telemetry.total_requests == 11610
    assert telemetry.total_errors == 1555
    assert telemetry.peak_error_rate_pct == 30.0
    assert telemetry.p99_latency_ms is not None and telemetry.p99_latency_ms >= 8400.0
    assert len(telemetry.by_service) == 2
    assert telemetry.by_service[0].service == "checkout-api"


def test_polars_timeline_sorting_and_deltas() -> None:
    events = load_timeline(
        EXAMPLES_DIR / "timeline.csv",
        incident_started_at="2026-12-20T14:05:00Z",
    )
    assert len(events) == 7
    assert events[0].timestamp == "2026-12-20T14:04:00Z"
    assert events[0].delta_from_start_min == -1.0
    assert events[1].delta_from_start_min == 0.0
    assert events[-1].delta_from_start_min == 37.0


def test_external_sanitization_strips_internal_details() -> None:
    raw = (
        "Host pg-primary-01.prod.internal (10.42.8.15) failed on PD-99412.\n"
        "Traceback (most recent call last):\n"
        '  File "/app/repo.py", line 10, in query\n'
        "    raise RuntimeError('boom')\n"
    )
    cleaned = sanitize_for_external(raw, {"custom_patterns": [r"PD-\d+"]})
    assert "pg-primary-01.prod.internal" not in cleaned
    assert "10.42.8.15" not in cleaned
    assert "PD-99412" not in cleaned
    assert "Traceback" not in cleaned
    assert "[internal-host]" in cleaned
    assert "[redacted-ip]" in cleaned


def test_internal_vs_external_rendering_and_pdf_oxide_roundtrip(tmp_path: Path) -> None:
    incident = json.loads((EXAMPLES_DIR / "incident.json").read_text(encoding="utf-8"))
    kpis = compute_kpis(incident)
    timeline = load_timeline(EXAMPLES_DIR / "timeline.csv", incident["started_at"])
    telemetry = analyze_telemetry(EXAMPLES_DIR / "telemetry.csv")

    internal_md = render_report_markdown(
        incident=incident,
        kpis=kpis,
        audience="internal",
        timeline=timeline,
        telemetry=telemetry,
    )
    assert "Blameless Postmortem" in internal_md
    assert "Lessons Learned: Where We Got Lucky" in internal_md
    assert "Prevent" in internal_md and "Mitigate" in internal_md and "Detect" in internal_md
    assert "pg-primary-01.prod.internal" in internal_md
    assert "Telemetry Breakdown (Polars)" in internal_md
    assert "checkout-api" in internal_md

    external_md = render_report_markdown(
        incident=incident,
        kpis=kpis,
        audience="external",
        timeline=timeline,
        telemetry=telemetry,
    )
    assert "Incident Report:" in external_md
    assert "pg-primary-01.prod.internal" not in external_md
    assert "10.42.8.15" not in external_md
    assert "Traceback" not in external_md
    assert "Prevention Commitments" in external_md

    # Compile styled Google SRE HTML to real PDFs via pdf_oxide and verify round-trip text extraction
    internal_html = render_report_html(
        incident=incident,
        kpis=kpis,
        audience="internal",
        timeline=timeline,
        telemetry=telemetry,
    )
    internal_pdf = tmp_path / "internal.pdf"
    ver_int = render_html_to_pdf(internal_html, internal_pdf, title="Internal Postmortem")
    assert ver_int.page_count >= 1
    assert ver_int.size_bytes > 500
    assert ver_int.extracted_chars > 200

    external_html = render_report_html(
        incident=incident,
        kpis=kpis,
        audience="external",
        timeline=timeline,
        telemetry=telemetry,
    )
    assert "pg-primary-01.prod.internal" not in external_html
    external_pdf = tmp_path / "external.pdf"
    ver_ext = render_html_to_pdf(external_html, external_pdf, title="Client Incident Report")
    assert ver_ext.page_count >= 1
    assert ver_ext.size_bytes > 500
    assert ver_ext.extracted_chars > 100

    # Also verify Markdown-to-PDF fallback path works
    md_pdf = tmp_path / "markdown_fallback.pdf"
    ver_md = render_markdown_to_pdf(external_md, md_pdf, title="Markdown Fallback")
    assert ver_md.page_count >= 1


def test_cli_generate_with_custom_format_and_init_format(tmp_path: Path) -> None:
    out_dir = tmp_path / "reports"
    rc = main(
        [
            "generate",
            "--incident",
            str(EXAMPLES_DIR / "incident.json"),
            "--timeline",
            str(EXAMPLES_DIR / "timeline.csv"),
            "--telemetry",
            str(EXAMPLES_DIR / "telemetry.csv"),
            "--template",
            str(EXAMPLES_DIR / "custom-client-format.json"),
            "--audience",
            "external",
            "--format",
            "both",
            "--out-dir",
            str(out_dir),
        ]
    )
    assert rc == 0
    md_file = out_dir / "inc-2026-042-rca-external.md"
    pdf_file = out_dir / "inc-2026-042-rca-external.pdf"
    assert md_file.exists()
    assert pdf_file.exists()
    md_text = md_file.read_text(encoding="utf-8")
    assert "Acme Customer Incident Report" in md_text
    assert "Actions to Prevent Recurrence" in md_text
    assert "pg-primary-01.prod.internal" not in md_text

    ver = verify_pdf(pdf_file)
    assert ver.page_count >= 1

    # Also test scaffolding a custom format
    fmt_path = tmp_path / "my-format.json"
    rc2 = main(["init-format", "--name", "ops-sev1", "--audience", "internal", "--out", str(fmt_path)])
    assert rc2 == 0
    spec = json.loads(fmt_path.read_text(encoding="utf-8"))
    assert spec["name"] == "ops-sev1"
    assert spec["audience"] == "internal"
    assert len(spec["sections"]) > 0
