---
name: incident-response
description: Run an incident that needs roles, regular updates, and a timeline, in Google SRE style (IMAG / Incident Command System), or design a custom incident format. Covers severity, internal and client updates, handoffs, and the input for an RCA. Use for /incident-response.
disable-model-invocation: true
---

# Incident response

`/incident-triage` finds and fixes. This skill keeps command, communication, and the record straight. Mitigate before you explain.

## Severity

| Severity | Means | Update every |
|---|---|---|
| SEV1 | Full outage, data loss, or a security breach | 15 min |
| SEV2 | Major feature broken, or many users affected | 30 min |
| SEV3 | Partial problem with a workaround | 2 h |
| SEV4 | No real user impact | next working day |

## Roles

You are the Incident Commander: you own severity, decisions, and handoffs. For SEV3 and SEV4, hold every role yourself. For SEV1 and SEV2, add at most two workers beside any triage scouts:

- **Scribe:** keeps the timeline and the record in UTC.
- **Communications:** drafts internal and client updates on time.

## The record

Everything lives in `.jstack/incidents/<id>/`:

- `incident.json`: severity, people, UTC milestones (`started_at`, `detected_at`, `mitigated_at`, `resolved_at`), impact, cause, actions, and the separate `external_*` client fields. Start from `../rca-report/templates/incident.json`.
- `timeline.csv`: `timestamp,actor,category,summary,evidence,audience`. Only add rows, never rewrite them. A row is internal unless `audience` says `both` or `external`.
- `telemetry.csv`: `timestamp,service,requests,errors,latency_ms`.
- `updates/`: drafts. A client update waits for the user's approval, and contains no host names, credentials, stack traces, or guesses.

Templates: `templates/default-internal.md`, `templates/default-external.md`, and `templates/on-call-handoff.md` for a shift change or a new commander.

## Close

Resolved means the alerts and the number users felt stayed healthy through an agreed watch period. Record the times, then pass the folder to `/rca-report`.

## Custom format

Use a format from `.jstack/incident-formats/` in the workspace, or `~/.agents/jstack/incident-formats/`, if there is one. To design one, ask for: name and audience, severity levels and update times, required fields, ordered sections, extra patterns to block for clients (`redaction.custom_patterns`), and page size, color, and logo. Save it as `.jstack/incident-formats/<name>.json`, following `templates/custom-format.schema.json`. `jstack-report` reads the same file.

**Reply:** incident ID, severity and status, what changed since the last update, drafts marked internal or client, and the time of the next update.
