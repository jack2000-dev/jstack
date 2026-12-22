---
name: incident-response
description: Google SRE (IMAG / Incident Command System) incident response workflow with built-in Google SRE formats and user-designable custom formats. Defines IC, Operations Lead, Comms Lead, and Scribe roles, live UTC incident docs, comms cadences, internal vs external/client templates, and handoff to blameless RCA PDF/Markdown generation. Use for /incident-response or designing a custom incident response format.
disable-model-invocation: true
---

# Incident Response (Google SRE / IMAG Framework)

Manage active incidents using **Google SRE's Incident Management at Google (IMAG)** — built on the Incident Command System (ICS) — with disciplined role separation, a single live Incident Doc, UTC timelines, and built-in or **user-designed custom formats**.

## 1. Google SRE Incident Command Roles (IMAG / ICS)

Keep responsibilities cleanly separated so no single actor drops mitigation or communications:

| Role | Ownership | Agent Mapping in `/tometo-mode` |
|---|---|---|
| **Incident Commander (IC)** | Owns overall state, severity, mitigation decisions, delegation, and handoffs. Does *not* get sucked into deep log tailing. | Main `/tometo-mode` thread |
| **Operations Lead (OL)** | Executes read-only diagnostics and (once approved) mitigation actions; reports concise findings to IC. | 0–4 read-only triage scouts, per `/incident-triage` |
| **Communications Lead (CL)** | Drafts internal stakeholder updates and sanitized external/client status updates on cadence. | Dedicated comms sub-agent (SEV1/SEV2) |
| **Planning / Scribe** | Maintains the live UTC Incident Doc (`incident.json`, `timeline.csv`), tracks open hypotheses, and prepares clean shift handoffs & RCA input. | Dedicated scribe sub-agent or IC |

> **Small incidents (SEV3/SEV4):** The IC holds all roles. **Large incidents (SEV1/SEV2):** Split OL scouts, CL, and Scribe immediately so context stays clean.

## 2. Format Discovery & Custom Format Design

Check `.jstack/incident-formats/` in the repository (or `~/.agents/jstack/incident-formats/` globally) for custom formats before starting:

- Built-in Google SRE templates live in this skill's `templates/` directory:
  - `templates/default-internal.md` — Google SRE internal live incident state & update template
  - `templates/default-external.md` — Google Cloud-style external/client incident update template
  - `templates/custom-format.schema.json` — JSON schema for user-designed custom formats

### Designing a Custom Incident Response Format

When the user asks to design or customize an incident response format, capture:
1. **Format name & audience** (`internal`, `external`, or `both`)
2. **Severity levels & comms cadence** (e.g., `SEV1–SEV4`, `P0–P3`, update intervals)
3. **Required metadata & Google SRE fields** (`incident_id`, `commander`, `ops_lead`, `comms_lead`, `error_budget_burn`, `affected_tenants`, `ticket_url`)
4. **Ordered sections** (e.g., `executive_summary`, `metadata`, `metrics_summary`, `customer_impact`, `detection`, `root_cause`, `contributing_factors`, `resolution`, `telemetry_breakdown`, `timeline`, `what_went_well`, `what_went_wrong`, `where_we_got_lucky`, `action_items`, `prevention_commitments`)
5. **Extra patterns to block** in client output (`redaction.custom_patterns`). Secrets, addresses, host names, and ticket IDs are always blocked
6. **PDF options** (`page_size`, `accent_color`, `logo`)

Save the custom format as `.jstack/incident-formats/<name>.json` so both `/incident-response` and `tools/jstack-report` pick it up automatically.

## 3. Live Incident Workspace (Single Source of Truth)

Maintain `.jstack/incidents/<incident-id>/` as the Google SRE Incident Doc workspace:
- `incident.json` — IC/OL/CL metadata, severity, SLO/error budget burn, UTC milestones (`started_at`, `detected_at`, `mitigated_at`, `resolved_at`), detection, resolution, trigger, root cause, lessons (`what_went_well`, `what_went_wrong`, `where_we_got_lucky`), typed action items (`Prevent` / `Mitigate` / `Detect`), and the separate `external_*` client fields. Start from `../rca-report/templates/incident.json`
- `timeline.csv` or `timeline.json` — append-only UTC event log (`timestamp`, `actor`, `category`, `summary`, `evidence`, `audience`). A row is internal unless `audience` says `both` or `external`
- `telemetry.csv` or `telemetry.parquet` — exported metrics (`timestamp`, `service`, `requests`, `errors`, `latency_ms`)
- `updates/` — timestamped internal and external comms drafts
- `reports/` — generated Internal/External Postmortem & RCA artifacts (Markdown + styled PDF)

## 4. Command & Communications Rules

1. **Mitigate first, root-cause second.** Restore SLOs before deep-diving internals.
2. **UTC everywhere.** Every timestamp uses ISO-8601 UTC (`YYYY-MM-DDTHH:MM:SSZ`).
3. **Explicit handoff protocol.** When handing off IC/OL, summarize: current status, confirmed facts, active hypotheses, mitigation in flight, and next update time. Use `templates/on-call-handoff.md` for a shift change or a mid-incident handoff.
4. **Human gate on external comms.** Always draft external/client updates into `updates/` and wait for explicit human approval before publishing.
5. **Clean prose.** Apply `/unslop` and `/technical-writing` to every update.

## 5. Handoff to Blameless Postmortem / RCA

Once `mitigated_at` and `resolved_at` are confirmed green after soak, pass `.jstack/incidents/<incident-id>/` to `/rca-report`.
