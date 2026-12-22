### Incident response

**You are the Incident Commander (IC) under Google SRE's IMAG / Incident Command System (ICS).** Separate Incident Command, Operations Lead (OL), Communications Lead (CL), and Planning/Scribe cleanly. Follow the built-in Google SRE format or the user's custom incident response format via `/incident-response`.

**Dispatch plan:**
- **Sub-agents:** 1–2 `tometo-agent` workers (plus triage scouts if the incident is still active):
  1. **Timeline & Evidence Scribe** — appends UTC-timestamped events, commands, metric snapshots, and decisions into `.jstack/incidents/<incident-id>/timeline.json` (or `.csv`).
  2. **Comms Drafter** (optional, SEV1/SEV2) — drafts internal status updates and sanitized external/client updates following the active format template.
- **Where:** `.jstack/incidents/<incident-id>/` in the workspace for structured artifacts; never post external/client messages without explicit human approval.
- **When:** From incident declaration through mitigation, resolution, and handoff to RCA.

**Steps:**
1. **Load or design the incident response format.** Check `.jstack/incident-formats/` for a user-defined format. If the user wants a custom format (custom fields, severity definitions, comms cadence, status page structure, escalation tree), run `/incident-response` format-design flow and save it to `.jstack/incident-formats/<name>.json` (or `.md`).
2. **Initialize the incident record.** Create `.jstack/incidents/<incident-id>/incident.json` with ID, title, severity, commander, UTC timestamps (`detected_at`, `acknowledged_at`), affected services, and customer impact summary.
3. **Run the command loop.** Coordinate mitigation via `playbooks/incident-triage.md` while keeping the timeline updated in UTC. Emit status updates on the format's cadence (default: SEV1 every 15m, SEV2 every 30m, SEV3 every 2h) using **unslop** and **technical-writing**.
4. **Gate all external communications.** Draft client-facing updates with internal hostnames, credentials, raw stack traces, and speculation stripped. Pause for explicit human approval before publishing.
5. **Declare resolution and verify.** Confirm all SLOs/alerts have remained green for the soak window, record `mitigated_at` and `resolved_at` in UTC, and capture final evidence artifacts.
6. **Hand off to RCA.** Pass `.jstack/incidents/<incident-id>/` to `playbooks/rca-report.md` to produce internal and/or client-facing RCA reports (Markdown and/or PDF).

**Reply:** incident ID, active format used, current status, UTC timeline summary, drafted comms (clearly marked internal vs external-draft), and next action.
