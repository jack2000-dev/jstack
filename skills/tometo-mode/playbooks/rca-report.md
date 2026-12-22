### RCA report

**Produce a Google SRE-style blameless, evidence-backed Postmortem & Root Cause Analysis report tailored to the chosen audience (`internal`, `external`, or `both`) and output format (`markdown`, `pdf`, or `both`).** Include Google SRE's core sections (Impact & Error Budget Burn, Detection, Root Cause & Trigger, Resolution, Lessons Learned including **Where We Got Lucky**, and Action Items typed as `Prevent` / `Mitigate` / `Detect`). Use `polars` to crunch telemetry/timeline data and `pdf_oxide` to generate executive-styled PDFs via `/rca-report` and `tools/jstack-report`.

**Dispatch plan:**
- **Sub-agents:** 2–3 `tometo-agent` workers:
  1. **Telemetry & Timeline Analyst** — ingests raw CSV/JSON/Parquet metrics and incident logs using `polars`, computing exact UTC durations (TTD, TTM, TTR), p50/p95/p99 latency, error rate peaks, and affected service breakdown.
  2. **Change & Causal Analyst** — traces trigger vs systemic root cause(s), contributing factors, what went well, what went wrong, and concrete preventative action items with owners and priorities.
  3. **Accuracy & Sanitization Reviewer** (optional `interrogate` pass for SEV1/client reports) — verifies every metric/timestamp against raw artifacts and ensures zero internal leakage in external/client reports.
- **Where:** Local workspace (`.jstack/incidents/<incident-id>/` or user-specified output path).
- **When:** After mitigation is stable and telemetry/timeline artifacts are captured.

**Steps:**
1. **Confirm audience, format, and template.** Determine:
   - **Audience:** `internal` (deep technical: exact services, queries, stack traces, configs, blameless systemic actions), `external` (client-facing: executive summary, customer impact, sanitized root cause, remediation & prevention commitments), or `both`.
   - **Output format:** `markdown`, `pdf` (compiled via `pdf_oxide`), or `both`.
   - **Template:** Built-in jstack RCA template or a user-designed template in `.jstack/incident-formats/`.
2. **Collect and crunch evidence with `polars`.** Assemble `incident.json` and any telemetry/timeline files (`.csv`, `.json`, `.parquet`). Run `tools/jstack-report` so `polars` computes verified KPIs (duration, TTD, TTM, TTR, peak error rate, latency percentiles, timeline deltas) instead of hand-calculating numbers (**principle-explain-the-number**, **principle-build-the-lever**).
3. **Separate trigger, root cause, and contributing factors.** Apply **principle-fix-root-causes** and **principle-evidence-over-intuition**. Cite exact evidence for every claim. Define concrete, verifiable action items (owner, priority, due date, verification check).
4. **Generate the report(s).** Run `jstack-report` for each requested audience (`--audience internal` / `--audience external`) and format (`--format md` / `--format pdf` / `--format both`), passing `--template <path>` if using a user-designed format.
5. **Verify generated artifacts.** For every PDF generated, verify it opens cleanly and contains the expected sections/metrics by reading it back with `pdf_oxide.PdfDocument` (**principle-prove-it-works**). For external/client reports, run a sanitization check confirming no internal IPs, hostnames, credentials, or raw stack traces leaked.
6. **Review prose.** Run **unslop** and **technical-writing** over the narrative sections. Pause for explicit human review before sending any external/client report.

**Reply:** output file paths (Markdown and/or PDF), audience(s) generated, key computed metrics (TTD/TTM/TTR/impact), root cause summary, action item count, and PDF verification result.
