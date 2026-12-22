---
name: rca-report
description: Generate Google SRE-style blameless, evidence-backed Postmortem & Root Cause Analysis (RCA) reports for internal engineering or external clients (or both) in Markdown and styled PDF using pdf_oxide and polars. Supports built-in Google SRE formats and user-designed custom formats. Use for /rca-report or post-incident analysis.
disable-model-invocation: true
---

# RCA & Blameless Postmortem Report (Google SRE Best Practice)

Produce rigorous, **blameless** Postmortem & Root Cause Analysis (RCA) reports following the **Google SRE Postmortem Culture** — backed by `polars`-crunched telemetry and compiled to clean Markdown or executive-styled PDF via `pdf_oxide`.

## 1. Audience Selection (Internal Google SRE Postmortem vs External / Client Report)

Always confirm which audience(s) the user wants (`internal`, `external`, or `both`) and which output format(s) (`markdown`, `pdf`, or `both`):

| Dimension | Internal Postmortem (`--audience internal`) | External / Client RCA (`--audience external`) |
|---|---|---|
| **Framework** | Google SRE Book / Workbook Blameless Postmortem | Google Cloud Incident Report style |
| **Core Sections** | Metadata, Executive Summary, Impact & Error Budget Burn, Detection, Root Cause & Trigger, Contributing Factors, Resolution & Recovery, Polars Telemetry Breakdown, UTC Timeline, Lessons Learned (**What Went Well**, **What Went Wrong**, **Where We Got Lucky**), Typed Action Items (`Prevent` / `Mitigate` / `Detect`) | Incident Overview, Executive Summary, Impact Window & Recovery, Customer Impact, Root Cause, Key Milestones (UTC), Remediation & Prevention Commitments |
| **Sanitization** | Full internal fidelity (no secrets/credentials) | **Strict redaction**: strips internal hostnames, private IPs, raw stack traces, internal ticket/page IDs, individual names |
| **Action Items** | Categorized as **`Prevent`**, **`Mitigate`**, or **`Detect`** with Priority (`P0`–`P2`), Owner, Bug/Ticket, Due Date, and Verification Check | Customer-visible prevention commitments & target timeframes |
| **Approval gate** | Peer-reviewed internally (blameless review) | **Always pause for explicit human sign-off before sending to clients** |

## 2. Modern Report Engine (`polars` + `pdf_oxide`)

Use the bundled CLI `jstack-report` instead of hand-calculating metrics or manually assembling PDFs (**principle-build-the-lever**, **principle-explain-the-number**).

If `jstack-report` is not on PATH (for example after an `npx skills` install without cloning the repo), install it once with:

```bash
uv tool install "git+https://github.com/jack2000-dev/jstack.git#subdirectory=tools/jstack-report"
```

Then run (or use `uv run --project tools/jstack-report jstack-report` inside a local clone):

```bash
jstack-report generate \
  --incident .jstack/incidents/INC-001/incident.json \
  --timeline .jstack/incidents/INC-001/timeline.csv \
  --telemetry .jstack/incidents/INC-001/telemetry.csv \
  --audience both \
  --format both \
  --out-dir .jstack/incidents/INC-001/reports
```

With a user-designed custom format:

```bash
uv run --project tools/jstack-report jstack-report generate \
  --incident .jstack/incidents/INC-001/incident.json \
  --template .jstack/incident-formats/my-format.json \
  --audience external \
  --format pdf \
  --out-dir .jstack/incidents/INC-001/reports
```

What the engine does behind the scenes:
1. **`polars`** ingests timeline and telemetry files (`.csv`, `.json`, `.parquet`), validates UTC timestamps, and computes exact TTD, TTM, TTR, total impact duration, p50/p95/p99 latency, peak error rate, and per-service breakdowns.
2. **Google SRE Renderer & Sanitizer** renders the chosen audience (`internal` or `external`) using the built-in Google SRE structure or a user-designed custom format, applying automatic redaction rules for external/client output.
3. **`pdf_oxide`** compiles the rendered report directly to a fast, executive-styled PDF via Rust bindings (`Pdf.from_html` with Google SRE print CSS — severity badge, KPI summary bar, clean tables, and typography), and verifies the resulting PDF round-trip via `PdfDocument` (**principle-prove-it-works**).

## 3. Google SRE Blameless Postmortem Bar

1. **Blameless by design.** Assume engineers acted with the best information available at the time. Focus on systems, tooling, guardrails, and processes — never individuals.
2. **Separate Trigger, Root Cause, Detection, and Resolution.** Always answer: *How was it detected? Why wasn't it detected sooner? What mitigated it vs what permanently fixes it?* (**principle-fix-root-causes**, **principle-evidence-over-intuition**).
3. **Always include "Where We Got Lucky".** Near-misses reveal latent risks before the next outage.
4. **Type every Action Item (`Prevent`, `Mitigate`, or `Detect`).** Every P0/P1 action item must have an owner, due date, and structural verification check (**principle-encode-lessons-in-structure**).
5. **Prose is unslopped.** Run `/unslop` and `/technical-writing` before finalizing.
