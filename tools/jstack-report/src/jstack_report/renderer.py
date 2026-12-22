"""Google SRE Postmortem & RCA renderer supporting internal, external (client), and custom formats (Markdown + styled HTML)."""

from __future__ import annotations

import html
from typing import Any

from jstack_report.analytics import IncidentKPIs, TelemetrySummary, TimelineEvent
from jstack_report.sanitize import sanitize_for_external

# Google SRE Book / Workbook Blameless Postmortem default structure
DEFAULT_INTERNAL_SECTIONS: list[dict[str, Any]] = [
    {"id": "metadata", "heading": "Postmortem Header"},
    {"id": "executive_summary", "heading": "Executive Summary"},
    {"id": "metrics_summary", "heading": "Impact & SLO Metrics (UTC)"},
    {"id": "customer_impact", "heading": "Customer & Service Impact"},
    {"id": "detection", "heading": "Detection"},
    {"id": "root_cause", "heading": "Root Causes & Trigger"},
    {"id": "contributing_factors", "heading": "Contributing Factors"},
    {"id": "resolution", "heading": "Resolution & Recovery"},
    {"id": "telemetry_breakdown", "heading": "Telemetry Breakdown (Polars)"},
    {"id": "timeline", "heading": "UTC Incident Timeline"},
    {"id": "what_went_well", "heading": "Lessons Learned: What Went Well"},
    {"id": "what_went_wrong", "heading": "Lessons Learned: What Went Wrong"},
    {"id": "where_we_got_lucky", "heading": "Lessons Learned: Where We Got Lucky"},
    {"id": "action_items", "heading": "Action Items (Prevent / Mitigate / Detect)"},
]

# Google Cloud Incident Report style external/client structure
DEFAULT_EXTERNAL_SECTIONS: list[dict[str, Any]] = [
    {"id": "metadata", "heading": "Incident Overview"},
    {"id": "executive_summary", "heading": "Executive Summary"},
    {"id": "metrics_summary", "heading": "Impact Window & Recovery"},
    {"id": "customer_impact", "heading": "Customer Impact"},
    {"id": "root_cause", "heading": "Root Cause"},
    {"id": "resolution", "heading": "Remediation"},
    {"id": "timeline", "heading": "Key Milestones (UTC)"},
    {"id": "prevention_commitments", "heading": "Prevention Commitments"},
]


def _fmt_min(val: float | None) -> str:
    if val is None:
        return "N/A"
    return f"{val:.1f} min"


def _fmt_ms(val: float | None) -> str:
    if val is None:
        return "N/A"
    return f"{val:.1f} ms"


def _resolve_title_and_sections(
    incident: dict[str, Any],
    audience: str,
    custom_format: dict[str, Any] | None,
) -> tuple[str, str, list[dict[str, Any]]]:
    if audience not in {"internal", "external"}:
        raise ValueError(f"Unsupported audience: {audience!r} (expected 'internal' or 'external')")

    is_external = audience == "external"
    incident_id = incident.get("incident_id", "INC-UNKNOWN")
    title = incident.get("title", "Untitled Incident")
    severity = incident.get("severity", "SEV2")
    org = (custom_format or {}).get("organization") or incident.get("organization") or ""

    if custom_format and custom_format.get("title_template"):
        doc_title = custom_format["title_template"].format(
            incident_id=incident_id,
            title=title,
            severity=severity,
            audience=audience.capitalize(),
            organization=org,
        )
    elif is_external:
        doc_title = f"Incident Report: {title} ({incident_id})"
    else:
        doc_title = f"[{severity}] Blameless Postmortem: {title} ({incident_id})"

    if custom_format and custom_format.get("sections"):
        sections = [
            s
            for s in custom_format["sections"]
            if not s.get("include_for") or audience in s["include_for"]
        ]
    else:
        sections = DEFAULT_EXTERNAL_SECTIONS if is_external else DEFAULT_INTERNAL_SECTIONS

    return doc_title, org, sections


def render_report_markdown(
    incident: dict[str, Any],
    kpis: IncidentKPIs,
    audience: str,
    timeline: list[TimelineEvent] | None = None,
    telemetry: TelemetrySummary | None = None,
    custom_format: dict[str, Any] | None = None,
) -> str:
    """Render a Google SRE Internal Postmortem or External (Client) RCA report in Markdown."""
    doc_title, org, sections = _resolve_title_and_sections(incident, audience, custom_format)
    is_external = audience == "external"
    redaction_cfg = (custom_format or {}).get("redaction", {})

    def clean(text: str) -> str:
        return sanitize_for_external(text, redaction_cfg) if is_external else text

    lines: list[str] = [f"# {clean(doc_title)}", ""]
    if org:
        lines.append(f"**Organization:** {org}  ")
    lines.append(
        f"**Audience:** {'External / Client' if is_external else 'Internal Engineering (Google SRE Blameless Postmortem)'}  "
    )
    lines.append("")

    for section in sections:
        body = _render_section_md(
            sec_id=section["id"],
            incident=incident,
            kpis=kpis,
            timeline=timeline or [],
            telemetry=telemetry,
            is_external=is_external,
            clean=clean,
        )
        if body:
            lines.append(f"## {section['heading']}")
            lines.append("")
            lines.append(body)
            lines.append("")

    return "\n".join(lines).strip() + "\n"


def render_report_html(
    incident: dict[str, Any],
    kpis: IncidentKPIs,
    audience: str,
    timeline: list[TimelineEvent] | None = None,
    telemetry: TelemetrySummary | None = None,
    custom_format: dict[str, Any] | None = None,
) -> str:
    """Render a clean Google SRE-styled HTML document suitable for pdf_oxide.Pdf.from_html()."""
    doc_title, org, sections = _resolve_title_and_sections(incident, audience, custom_format)
    is_external = audience == "external"
    redaction_cfg = (custom_format or {}).get("redaction", {})
    pdf_cfg = (custom_format or {}).get("pdf") or {}
    accent = str(pdf_cfg.get("accent_color") or "#1a73e8")
    severity = str(incident.get("severity", "SEV2"))

    def clean(text: str) -> str:
        return sanitize_for_external(text, redaction_cfg) if is_external else text

    def esc(text: str) -> str:
        return html.escape(clean(text))

    sev_colors = {
        "SEV1": "#d93025",
        "P0": "#d93025",
        "SEV2": "#e37400",
        "P1": "#e37400",
        "SEV3": "#1a73e8",
        "P2": "#1a73e8",
        "SEV4": "#188038",
    }
    sev_bg = sev_colors.get(severity.upper(), accent)

    section_html_parts: list[str] = []
    for section in sections:
        body_html = _render_section_html(
            sec_id=section["id"],
            incident=incident,
            kpis=kpis,
            timeline=timeline or [],
            telemetry=telemetry,
            is_external=is_external,
            esc=esc,
        )
        if body_html:
            section_html_parts.append(
                f"<section><h2>{html.escape(section['heading'])}</h2>{body_html}</section>"
            )

    audience_label = "External / Client Report" if is_external else "Internal Blameless Postmortem (Google SRE)"
    org_line = f"<span class='meta-pill'>{html.escape(org)}</span> " if org else ""
    badge_html = (
        f"<span class='sev-badge' style='background:{sev_bg};'>{html.escape(severity)}</span> "
        if not is_external
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{esc(doc_title)}</title>
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #202124;
    line-height: 1.5;
    font-size: 10.5pt;
    margin: 28px 34px;
  }}
  header {{
    border-bottom: 2px solid {accent};
    padding-bottom: 12px;
    margin-bottom: 18px;
  }}
  h1 {{
    font-size: 18pt;
    margin: 0 0 8px 0;
    color: #111827;
  }}
  h2 {{
    font-size: 12.5pt;
    color: {accent};
    border-bottom: 1px solid #dadce0;
    padding-bottom: 4px;
    margin: 18px 0 8px 0;
  }}
  .header-meta {{
    font-size: 9pt;
    color: #5f6368;
  }}
  .sev-badge {{
    display: inline-block;
    color: #ffffff;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 4px;
    font-size: 8.5pt;
  }}
  .meta-pill {{
    display: inline-block;
    background: #f1f3f4;
    color: #3c4043;
    padding: 2px 8px;
    border-radius: 4px;
    font-weight: 600;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 9.2pt;
  }}
  th, td {{
    border: 1px solid #dadce0;
    padding: 6px 8px;
    text-align: left;
    vertical-align: top;
  }}
  th {{
    background: #f8f9fa;
    color: #3c4043;
    font-weight: 600;
  }}
  ul {{
    margin: 6px 0 10px 18px;
    padding: 0;
  }}
  li {{
    margin-bottom: 4px;
  }}
  p {{
    margin: 6px 0;
  }}
  pre {{
    background: #f8f9fa;
    border: 1px solid #dadce0;
    padding: 8px 10px;
    font-size: 8.5pt;
    white-space: pre-wrap;
    word-break: break-word;
  }}
  .type-pill {{
    display: inline-block;
    background: #e8f0fe;
    color: #1967d2;
    font-weight: 600;
    padding: 1px 6px;
    border-radius: 3px;
    font-size: 8.2pt;
  }}
</style>
</head>
<body>
  <header>
    <h1>{esc(doc_title)}</h1>
    <div class="header-meta">{badge_html}{org_line}<span>{html.escape(audience_label)}</span></div>
  </header>
  {"".join(section_html_parts)}
</body>
</html>
"""


def _metadata_rows(incident: dict[str, Any], is_external: bool, clean: Any) -> list[tuple[str, str]]:
    rows = [
        ("Incident ID", str(incident.get("incident_id", "N/A"))),
        ("Severity", str(incident.get("severity", "N/A"))),
        ("Status", str(incident.get("status", "Resolved"))),
        ("Started (UTC)", str(incident.get("started_at", "N/A"))),
        ("Detected (UTC)", str(incident.get("detected_at", "N/A"))),
        ("Mitigated (UTC)", str(incident.get("mitigated_at", "N/A"))),
        ("Resolved (UTC)", str(incident.get("resolved_at", "N/A"))),
    ]
    if not is_external:
        if incident.get("commander"):
            rows.append(("Incident Commander (IC)", str(incident["commander"])))
        if incident.get("ops_lead"):
            rows.append(("Operations Lead (OL)", str(incident["ops_lead"])))
        if incident.get("comms_lead"):
            rows.append(("Communications Lead (CL)", str(incident["comms_lead"])))
        if incident.get("error_budget_burn"):
            rows.append(("Error Budget Burn", str(incident["error_budget_burn"])))
        services = incident.get("affected_services") or []
        if services:
            rows.append(("Affected Services", ", ".join(str(s) for s in services)))
    else:
        public_services = incident.get("public_services") or incident.get("affected_services") or []
        if public_services:
            rows.append(("Affected Capabilities", clean(", ".join(str(s) for s in public_services))))
    return rows


def _metrics_rows(
    incident: dict[str, Any],
    kpis: IncidentKPIs,
    telemetry: TelemetrySummary | None,
    is_external: bool,
) -> list[tuple[str, str]]:
    rows = [
        ("Total Impact Duration", _fmt_min(kpis.total_duration_min)),
        ("Time to Detect (TTD)", _fmt_min(kpis.ttd_min)),
        ("Time to Mitigate (TTM)", _fmt_min(kpis.ttm_min)),
        ("Time to Resolve (TTR)", _fmt_min(kpis.ttr_min)),
    ]
    if not is_external and incident.get("error_budget_burn"):
        rows.append(("Error Budget Burn", str(incident["error_budget_burn"])))
    if telemetry and telemetry.total_samples > 0:
        rows.append(("Overall Error Rate", f"{telemetry.overall_error_rate_pct:.2f}%"))
        rows.append(("Peak Error Rate", f"{telemetry.peak_error_rate_pct:.2f}%"))
        if telemetry.p95_latency_ms is not None:
            rows.append(("p95 Latency", _fmt_ms(telemetry.p95_latency_ms)))
        if telemetry.p99_latency_ms is not None:
            rows.append(("p99 Latency", _fmt_ms(telemetry.p99_latency_ms)))
    return rows


def _render_section_md(
    sec_id: str,
    incident: dict[str, Any],
    kpis: IncidentKPIs,
    timeline: list[TimelineEvent],
    telemetry: TelemetrySummary | None,
    is_external: bool,
    clean: Any,
) -> str:
    if sec_id == "metadata":
        rows = _metadata_rows(incident, is_external, clean)
        table = ["| Field | Value |", "| --- | --- |"]
        table.extend(f"| {k} | {v} |" for k, v in rows)
        return "\n".join(table)

    if sec_id == "executive_summary":
        summary = (
            incident.get("external_summary") or incident.get("summary") or ""
            if is_external
            else incident.get("internal_summary") or incident.get("summary") or ""
        )
        return clean(summary)

    if sec_id == "metrics_summary":
        rows = _metrics_rows(incident, kpis, telemetry, is_external)
        table = ["| Metric | Value |", "| --- | --- |"]
        table.extend(f"| {k} | {v} |" for k, v in rows)
        return "\n".join(table)

    if sec_id == "customer_impact":
        return clean(str(incident.get("customer_impact") or ""))

    if sec_id == "detection":
        return clean(str(incident.get("detection") or ""))

    if sec_id == "resolution":
        text = (
            incident.get("external_resolution") or incident.get("resolution") or ""
            if is_external
            else incident.get("resolution") or ""
        )
        return clean(str(text))

    if sec_id == "root_cause":
        if is_external:
            return clean(str(incident.get("external_root_cause") or incident.get("root_cause") or ""))
        parts: list[str] = []
        if incident.get("trigger"):
            parts.append(f"**Immediate Trigger:** {incident['trigger']}")
        if incident.get("root_cause"):
            parts.append(f"**Systemic Root Cause:** {incident['root_cause']}")
        if incident.get("technical_details"):
            parts.append(f"\n{incident['technical_details']}")
        return "\n\n".join(parts)

    if sec_id == "contributing_factors":
        factors = incident.get("contributing_factors") or []
        return "\n".join(f"- {clean(str(f))}" for f in factors)

    if sec_id == "telemetry_breakdown":
        if not telemetry or not telemetry.by_service:
            return ""
        lines = [
            "| Service | Samples | Requests | Errors | Error Rate | Peak Error Rate | p50 | p95 | p99 |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for svc in telemetry.by_service:
            lines.append(
                f"| {clean(svc.service)} | {svc.samples} | {svc.total_requests} | {svc.total_errors} "
                f"| {svc.error_rate_pct:.2f}% | {svc.peak_error_rate_pct:.2f}% "
                f"| {_fmt_ms(svc.p50_latency_ms)} | {_fmt_ms(svc.p95_latency_ms)} | {_fmt_ms(svc.p99_latency_ms)} |"
            )
        return "\n".join(lines)

    if sec_id == "timeline":
        if not timeline:
            return ""
        filtered = [e for e in timeline if not is_external or e.audience in {"both", "external", "public"}]
        if not filtered:
            return ""
        if is_external:
            lines = ["| Time (UTC) | Milestone |", "| --- | --- |"]
            for e in filtered:
                lines.append(f"| {e.timestamp} | {clean(e.summary)} |")
        else:
            lines = ["| Time (UTC) | T+ (min) | Actor | Category | Event | Evidence |", "| --- | ---: | --- | --- | --- | --- |"]
            for e in filtered:
                delta = f"+{e.delta_from_start_min:.1f}" if e.delta_from_start_min is not None else "-"
                lines.append(f"| {e.timestamp} | {delta} | {e.actor} | {e.category} | {e.summary} | {e.evidence} |")
        return "\n".join(lines)

    if sec_id in {"what_went_well", "what_went_wrong", "where_we_got_lucky"}:
        items = incident.get(sec_id) or []
        return "\n".join(f"- {clean(str(i))}" for i in items)

    if sec_id == "action_items":
        items = incident.get("action_items") or []
        if not items:
            return ""
        lines = [
            "| Type | Priority | Action | Owner | Bug/Ticket | Due Date | Verification |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for item in items:
            lines.append(
                f"| {item.get('type', 'Prevent')} | {item.get('priority', 'P1')} | {item.get('action', '')} "
                f"| {item.get('owner', 'TBD')} | {item.get('ticket', '-')} "
                f"| {item.get('due_date', 'TBD')} | {item.get('verification', 'TBD')} |"
            )
        return "\n".join(lines)

    if sec_id == "prevention_commitments":
        commitments = incident.get("prevention_commitments")
        if commitments:
            return "\n".join(f"- {clean(str(c))}" for c in commitments)
        items = incident.get("action_items") or []
        lines = []
        for item in items:
            if item.get("external_visible", True):
                due = item.get("due_date")
                suffix = f" (Target: {due})" if due else ""
                lines.append(f"- {clean(str(item.get('action', '')))}{suffix}")
        return "\n".join(lines)

    if sec_id == "custom_notes":
        return clean(str(incident.get("custom_notes") or ""))

    return ""


def _render_section_html(
    sec_id: str,
    incident: dict[str, Any],
    kpis: IncidentKPIs,
    timeline: list[TimelineEvent],
    telemetry: TelemetrySummary | None,
    is_external: bool,
    esc: Any,
) -> str:
    if sec_id == "metadata":
        rows = _metadata_rows(incident, is_external, lambda s: s)
        body = "".join(f"<tr><th>{html.escape(k)}</th><td>{esc(v)}</td></tr>" for k, v in rows)
        return f"<table><tbody>{body}</tbody></table>"

    if sec_id == "executive_summary":
        summary = (
            incident.get("external_summary") or incident.get("summary") or ""
            if is_external
            else incident.get("internal_summary") or incident.get("summary") or ""
        )
        return f"<p>{esc(summary)}</p>" if summary else ""

    if sec_id == "metrics_summary":
        rows = _metrics_rows(incident, kpis, telemetry, is_external)
        body = "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>" for k, v in rows)
        return f"<table><tbody>{body}</tbody></table>"

    if sec_id in {"customer_impact", "detection", "custom_notes"}:
        val = str(incident.get(sec_id) or "")
        return f"<p>{esc(val)}</p>" if val else ""

    if sec_id == "resolution":
        val = str(
            incident.get("external_resolution") or incident.get("resolution") or ""
            if is_external
            else incident.get("resolution") or ""
        )
        return f"<p>{esc(val)}</p>" if val else ""

    if sec_id == "root_cause":
        if is_external:
            val = str(incident.get("external_root_cause") or incident.get("root_cause") or "")
            return f"<p>{esc(val)}</p>" if val else ""
        parts: list[str] = []
        if incident.get("trigger"):
            parts.append(f"<p><strong>Immediate Trigger:</strong> {esc(str(incident['trigger']))}</p>")
        if incident.get("root_cause"):
            parts.append(f"<p><strong>Systemic Root Cause:</strong> {esc(str(incident['root_cause']))}</p>")
        if incident.get("technical_details"):
            parts.append(f"<pre>{esc(str(incident['technical_details']))}</pre>")
        return "".join(parts)

    if sec_id in {"contributing_factors", "what_went_well", "what_went_wrong", "where_we_got_lucky"}:
        items = incident.get(sec_id) or []
        if not items:
            return ""
        lis = "".join(f"<li>{esc(str(i))}</li>" for i in items)
        return f"<ul>{lis}</ul>"

    if sec_id == "telemetry_breakdown":
        if not telemetry or not telemetry.by_service:
            return ""
        head = "<tr><th>Service</th><th>Samples</th><th>Requests</th><th>Errors</th><th>Error Rate</th><th>Peak Error</th><th>p50</th><th>p95</th><th>p99</th></tr>"
        rows_html = []
        for svc in telemetry.by_service:
            rows_html.append(
                f"<tr><td>{esc(svc.service)}</td><td>{svc.samples}</td><td>{svc.total_requests}</td>"
                f"<td>{svc.total_errors}</td><td>{svc.error_rate_pct:.2f}%</td><td>{svc.peak_error_rate_pct:.2f}%</td>"
                f"<td>{_fmt_ms(svc.p50_latency_ms)}</td><td>{_fmt_ms(svc.p95_latency_ms)}</td><td>{_fmt_ms(svc.p99_latency_ms)}</td></tr>"
            )
        return f"<table><thead>{head}</thead><tbody>{''.join(rows_html)}</tbody></table>"

    if sec_id == "timeline":
        if not timeline:
            return ""
        filtered = [e for e in timeline if not is_external or e.audience in {"both", "external", "public"}]
        if not filtered:
            return ""
        if is_external:
            head = "<tr><th>Time (UTC)</th><th>Milestone</th></tr>"
            body = "".join(f"<tr><td>{html.escape(e.timestamp)}</td><td>{esc(e.summary)}</td></tr>" for e in filtered)
        else:
            head = "<tr><th>Time (UTC)</th><th>T+ (min)</th><th>Actor</th><th>Category</th><th>Event</th><th>Evidence</th></tr>"
            body = "".join(
                f"<tr><td>{html.escape(e.timestamp)}</td>"
                f"<td>{f'+{e.delta_from_start_min:.1f}' if e.delta_from_start_min is not None else '-'}</td>"
                f"<td>{html.escape(e.actor)}</td><td>{html.escape(e.category)}</td>"
                f"<td>{esc(e.summary)}</td><td>{esc(e.evidence)}</td></tr>"
                for e in filtered
            )
        return f"<table><thead>{head}</thead><tbody>{body}</tbody></table>"

    if sec_id == "action_items":
        items = incident.get("action_items") or []
        if not items:
            return ""
        head = "<tr><th>Type</th><th>Priority</th><th>Action</th><th>Owner</th><th>Ticket</th><th>Due</th><th>Verification</th></tr>"
        body = "".join(
            f"<tr><td><span class='type-pill'>{html.escape(str(item.get('type', 'Prevent')))}</span></td>"
            f"<td>{html.escape(str(item.get('priority', 'P1')))}</td>"
            f"<td>{esc(str(item.get('action', '')))}</td>"
            f"<td>{html.escape(str(item.get('owner', 'TBD')))}</td>"
            f"<td>{html.escape(str(item.get('ticket', '-')))}</td>"
            f"<td>{html.escape(str(item.get('due_date', 'TBD')))}</td>"
            f"<td>{esc(str(item.get('verification', 'TBD')))}</td></tr>"
            for item in items
        )
        return f"<table><thead>{head}</thead><tbody>{body}</tbody></table>"

    if sec_id == "prevention_commitments":
        commitments = incident.get("prevention_commitments")
        if commitments:
            lis = "".join(f"<li>{esc(str(c))}</li>" for c in commitments)
            return f"<ul>{lis}</ul>"
        items = [i for i in (incident.get("action_items") or []) if i.get("external_visible", True)]
        if not items:
            return ""
        li_parts: list[str] = []
        for item in items:
            due = item.get("due_date")
            suffix = f" (Target: {html.escape(str(due))})" if due else ""
            li_parts.append(f"<li>{esc(str(item.get('action', '')))}{suffix}</li>")
        return f"<ul>{''.join(li_parts)}</ul>"

    return ""
