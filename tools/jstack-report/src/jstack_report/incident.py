"""Turn incident.json, a timeline, and telemetry into a report source.

Internal reports show everything. External reports show only fields written for the
client. A missing client version is an error, never a fallback to the internal text.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from jstack_report.analytics import (
    IncidentKPIs,
    TelemetrySummary,
    TimelineEvent,
    analyze_telemetry,
    compute_kpis,
    error_rate_series,
    load_timeline,
)
from jstack_report.figures import ReportError

INTERNAL_SECTIONS = [
    {"id": "metadata", "heading": "Incident details"},
    {"id": "metrics_summary", "heading": "Impact in numbers"},
    {"id": "customer_impact", "heading": "Customer and service impact"},
    {"id": "detection", "heading": "Detection"},
    {"id": "root_cause", "heading": "Root cause and trigger"},
    {"id": "contributing_factors", "heading": "Contributing factors"},
    {"id": "resolution", "heading": "Resolution and recovery"},
    {"id": "telemetry_breakdown", "heading": "Telemetry"},
    {"id": "timeline", "heading": "Timeline (UTC)"},
    {"id": "what_went_well", "heading": "What went well"},
    {"id": "what_went_wrong", "heading": "What went wrong"},
    {"id": "where_we_got_lucky", "heading": "Where we got lucky"},
    {"id": "action_items", "heading": "Action items"},
]
EXTERNAL_SECTIONS = [
    {"id": "metrics_summary", "heading": "Impact at a glance"},
    {"id": "customer_impact", "heading": "What you experienced"},
    {"id": "root_cause", "heading": "What happened"},
    {"id": "resolution", "heading": "How we fixed it"},
    {"id": "timeline", "heading": "Timeline (UTC)"},
    {"id": "prevention_commitments", "heading": "What we are doing to prevent it"},
]
# Client field for each internal field that must be rewritten before a client sees it.
CLIENT_FIELD = {
    "title": "external_title",
    "summary": "external_summary",
    "root_cause": "external_root_cause",
    "resolution": "external_resolution",
    "affected_services": "public_services",
    "action_items": "prevention_commitments",
}
SECTION_FIELD = {"root_cause": "root_cause", "resolution": "resolution", "prevention_commitments": "action_items"}
SEVERITY_TONE = {"SEV1": "bad", "P0": "bad", "SEV2": "warn", "P1": "warn"}


def _cell(value: Any) -> str:
    return " ".join(str(value).split()).replace("|", "\\|")


def _table(head: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(map(_cell, row)) + " |" for row in rows])


def _bullets(items: list[Any]) -> str:
    return "\n".join(f"- {_cell(i)}" for i in items)


def _fence(name: str, body: str) -> str:
    ticks = "```"
    while ticks in body:
        ticks += "`"
    return f"{ticks}{name}\n{body}\n{ticks}"


def _minutes(value: float | None) -> str | None:
    if value is None:
        return None
    return f"{round(value, 1):g} min"


def _chart(path: Path, service: str, title: str, incident: dict[str, Any]) -> str:
    times, rates = error_rate_series(path, service)
    if len(times) < 2:
        return ""
    # ISO timestamps in one format compare in time order.
    marks = [
        {"x": incident[key], "label": label}
        for key, label in (("detected_at", "Detected"), ("mitigated_at", "Mitigated"))
        if incident.get(key) and times[0] <= incident[key] <= times[-1]
    ]
    spec = {"type": "line", "title": title, "unit": "%", "x": times, "series": {"Error rate": rates}, "marks": marks}
    return _fence("chart", yaml.safe_dump(spec, sort_keys=False, allow_unicode=True).rstrip())


def _kpis(kpis: IncidentKPIs, telemetry: TelemetrySummary | None, incident: dict[str, Any], external: bool) -> str:
    rows = [
        ("Service affected", _minutes(kpis.impact_min), "until service recovered"),
        ("Time to detect", _minutes(kpis.ttd_min), "from first impact"),
        ("Time to mitigate", _minutes(kpis.ttm_min), "from detection"),
        ("Time to resolve", _minutes(kpis.ttr_min), "from detection"),
    ]
    if not external:
        rows.append(("Start to close", _minutes(kpis.total_duration_min), "includes the watch period"))
        if telemetry and telemetry.total_requests:
            rows.append(("Peak error rate", f"{telemetry.peak_error_rate_pct:.1f}%", str(telemetry.peak_error_at or "")))
    lines = [f"{a} | {_cell(b)} | {_cell(c)}" for a, b, c in rows if b]
    return _fence("kpis", "\n".join(lines)) if lines else ""


def _telemetry(path: Path | None, telemetry: TelemetrySummary | None, incident: dict[str, Any]) -> str:
    if not path or not telemetry or not telemetry.by_service:
        return ""
    fmt = lambda v: "-" if v is None else f"{v:,.0f} ms"  # noqa: E731
    rows = [
        [s.service, f"{s.total_requests:,}", f"{s.total_errors:,}", f"{s.error_rate_pct:.2f}%",
         f"{s.peak_error_rate_pct:.2f}%", fmt(s.p50_latency_ms), fmt(s.p95_latency_ms), fmt(s.p99_latency_ms)]
        for s in telemetry.by_service
    ]
    table = _table(["Service", "Requests", "Errors", "Error rate", "Peak", "p50", "p95", "p99"], rows)
    charts = [_chart(path, s.service, f"Error rate: {s.service}", incident) for s in telemetry.by_service[:3]]
    note = "Latency percentiles are taken across samples in the file, not across single requests."
    return "\n\n".join([c for c in charts if c] + [table, note])


def _timeline(events: list[TimelineEvent], external: bool) -> str:
    tones = {"impact": "bad", "alert": "warn", "mitigation": "info", "mitigated": "good", "resolved": "good"}
    if external:
        events = [e for e in events if e.audience in {"both", "external", "public"}]
    if not events:
        return ""
    if external:
        lines = [f"{e.timestamp[11:16]} | {_cell(e.summary)} | {tones.get(e.category, '')}" for e in events]
        return _fence("timeline", "\n".join(lines))
    rows = [
        [e.timestamp[11:19], "-" if e.delta_from_start_min is None else f"{e.delta_from_start_min:+.1f}",
         e.actor, e.summary, e.evidence]
        for e in events
    ]
    return _table(["Time", "Min", "Actor", "Event", "Evidence"], rows)


def _section(sec: str, inc: dict[str, Any], external: bool, ctx: dict[str, Any]) -> str:
    if sec == "metrics_summary":
        return _kpis(ctx["kpis"], ctx["telemetry"], inc, external)
    if sec == "timeline":
        return _timeline(ctx["timeline"], external)
    if sec in {"customer_impact", "custom_notes"}:
        text = str(inc.get(sec) or "")
        shown = inc.get("external_chart") if external and sec == "customer_impact" else None
        if shown and ctx["telemetry_path"]:
            text += "\n\n" + _chart(ctx["telemetry_path"], shown["service"], f"Error rate: {shown['label']}", inc)
        return text.strip()
    if sec == "metadata":
        rows = [("Incident", inc.get("incident_id")), ("Severity", inc.get("severity")), ("Status", inc.get("status"))]
        rows += [(label, inc.get(key)) for label, key in (
            ("Started", "started_at"), ("Detected", "detected_at"), ("Mitigated", "mitigated_at"), ("Resolved", "resolved_at"))]
        if external:
            rows.append(("Affected", ", ".join(inc.get("public_services") or [])))
        else:
            rows += [("Commander", inc.get("commander")), ("Operations lead", inc.get("ops_lead")),
                     ("Communications lead", inc.get("comms_lead")), ("Error budget used", inc.get("error_budget_burn")),
                     ("Affected", ", ".join(inc.get("affected_services") or []))]
        return _table(["Field", "Value"], [[a, b] for a, b in rows if b])
    if external:
        if sec in {"root_cause", "resolution"}:
            return str(inc.get(CLIENT_FIELD[sec]) or "")
        if sec == "prevention_commitments":
            items = inc.get("prevention_commitments") or []
            return _bullets(items)
        return ""
    if sec == "root_cause":
        parts = [f"**{label}:** {inc[key]}" for label, key in (("Trigger", "trigger"), ("Root cause", "root_cause")) if inc.get(key)]
        if inc.get("technical_details"):
            parts.append(_fence("text", str(inc["technical_details"])))
        return "\n\n".join(parts)
    if sec == "telemetry_breakdown":
        return _telemetry(ctx["telemetry_path"], ctx["telemetry"], inc)
    if sec == "action_items":
        rows = [[i.get("type", ""), i.get("priority", ""), i.get("action", ""), i.get("owner", "unassigned"),
                 i.get("due_date", ""), i.get("verification", "")] for i in inc.get("action_items") or []]
        return _table(["Type", "Priority", "Action", "Owner", "Due", "How we verify"], rows) if rows else ""
    value = inc.get(sec) or ""
    return _bullets(value) if isinstance(value, list) else str(value)


def build_source(
    incident: dict[str, Any],
    audience: str,
    timeline: Path | None = None,
    telemetry: Path | None = None,
    custom: dict[str, Any] | None = None,
) -> str:
    custom = custom or {}
    external = audience == "external"
    sections = [
        s for s in custom.get("sections") or (EXTERNAL_SECTIONS if external else INTERNAL_SECTIONS)
        if audience in (s.get("include_for") or [audience])
    ]
    if external:
        needed = ["title", "summary", *(SECTION_FIELD[s["id"]] for s in sections if s["id"] in SECTION_FIELD)]
        missing = [CLIENT_FIELD[f] for f in needed if incident.get(f) and not incident.get(CLIENT_FIELD[f])]
        hidden = [s["id"] for s in sections if s["id"] in {
            "detection", "contributing_factors", "telemetry_breakdown", "action_items",
            "what_went_well", "what_went_wrong", "where_we_got_lucky"}]
        if hidden:
            raise ReportError(f"section(s) {hidden} are internal only; remove them from the client format")
        if missing:
            raise ReportError(
                f"the client version of this report is not written yet. Add {', '.join(missing)} to the incident file. "
                "Internal text is never used in its place."
            )

    ctx = {
        "kpis": compute_kpis(incident),
        "timeline": load_timeline(timeline, incident.get("started_at")) if timeline else [],
        "telemetry": analyze_telemetry(telemetry) if telemetry else None,
        "telemetry_path": telemetry,
    }
    prefix = "external_" if external else ""
    title = str(incident.get(f"{prefix}title") or incident.get("incident_id") or "Incident")
    severity = str(incident.get("severity") or "")
    if custom.get("title_template"):
        title = custom["title_template"].format(
            incident_id=incident.get("incident_id", ""), title=title, severity=severity,
            audience=audience.capitalize(), organization=custom.get("organization", ""))
    style = custom.get("pdf") or {}
    meta = {
        "title": title,
        "type": "Incident report" if external else "Blameless postmortem",
        "audience": audience,
        "client": incident.get("client"),
        "date": str(incident.get("resolved_at") or incident.get("started_at") or "")[:10],
        "author": custom.get("organization") or incident.get("organization"),
        "status": "good" if str(incident.get("status", "")).lower() == "resolved" else SEVERITY_TONE.get(severity, "info"),
        "status_text": incident.get("status"),
        "summary": incident.get(f"{prefix}summary"),
        "accent": style.get("accent_color"),
        "page": style.get("page_size"),
        "logo": style.get("logo"),
        "allow": incident.get("allow"),
    }
    parts = [f"## {s['heading']}\n\n{body}" for s in sections if (body := _section(s["id"], incident, external, ctx))]
    header = yaml.safe_dump({k: v for k, v in meta.items() if v}, sort_keys=False, allow_unicode=True)
    return f"---\n{header}---\n\n" + "\n\n".join(parts) + "\n"
