# jstack

**[`pstack`](https://github.com/backnotprop/pstack), built for heavy infrastructure work — 100% vendor-agnostic.**

`jstack` is a vendor-agnostic Agent Skills pack, playbook orchestrator, and reporting toolkit for any [Agent Skills](https://agentskills.io)-compatible AI coding and operations agent (Antigravity, Claude Code, Codex, OpenCode, Pi, Hermes, and others). Built on top of Lauren Tan's [`pstack`](https://github.com/backnotprop/pstack), `jstack` extends its rigorous engineering principles and sub-agent workflows to production infrastructure, incident command, blameless RCA reporting, and database architecture.

## What's Inside

### 1. `/tometo-mode` — Infrastructure-Grade Orchestrator
The front door ([`skills/tometo-mode/SKILL.md`](./skills/tometo-mode/SKILL.md)). Given any infrastructure or engineering goal, `/tometo-mode` emits a **Dispatch Plan** before acting:
- **Which playbook** to run (8 infrastructure playbooks + 22 engineering playbooks)
- **How many sub-agents** to spawn (`0–1` for scoped queries, `3–4` parallel read-only scouts for incident triage, `2–3` for RCA or architecture, `3` for `interrogate`/`arena` panels, canary-first `swarm` waves for fleet maintenance)
- **What, when, where, and how** to execute — enforcing **read-only before mutate**, **blast-radius bounds**, and **verified rollback before apply**

### 2. Google SRE Incident Triage & Customizable Incident Response (IMAG / ICS)
- **[`/incident-triage`](./skills/incident-triage/SKILL.md)** (`playbooks/incident-triage.md`): SEV1–SEV4 classification, 3–4 parallel read-only scouts (telemetry/logs, deploys/changes, compute/network, DB/storage), UTC timeline correlation, and mitigation-first ranking with rollback commands.
- **[`/incident-response`](./skills/incident-response/SKILL.md)** (`playbooks/incident-response.md`): Follows **Google SRE's Incident Management (IMAG / ICS)** roles (Incident Commander, Operations Lead, Communications Lead, Scribe), live UTC incident docs, comms cadence, and **user-designable incident response formats** (`.jstack/incident-formats/<name>.json`, matching [`custom-format.schema.json`](./skills/incident-response/templates/custom-format.schema.json)).

### 3. Google SRE Blameless Postmortem & Client RCA Reports (`pdf_oxide` + `polars`)
- **[`/rca-report`](./skills/rca-report/SKILL.md)** (`playbooks/rca-report.md`): Blameless Postmortem & Root Cause Analysis following Google SRE best practices (Impact & Error Budget Burn, Detection, Root Cause & Trigger, Resolution, **What Went Well / What Went Wrong / Where We Got Lucky**, and typed `Prevent` / `Mitigate` / `Detect` action items) for **Internal Engineering** (`internal`), **External / Client** (`external`, Google Cloud Incident Report style with automatic redaction), or **both**.
- **[`tools/jstack-report`](./tools/jstack-report/)**: Fast Python CLI powered by **`polars`** (UTC timeline deltas, TTD/TTM/TTR KPIs, p50/p95/p99/error-rate aggregation across `.csv`/`.json`/`.parquet`) and **`pdf_oxide`** (Rust-backed Google SRE-styled HTML/CSS PDF compilation + Markdown fallback and round-trip `PdfDocument` verification).

```bash
# Generate both Internal and Client-facing RCA reports in Markdown and PDF
uv run --project tools/jstack-report jstack-report generate \
  --incident tools/jstack-report/examples/incident.json \
  --timeline tools/jstack-report/examples/timeline.csv \
  --telemetry tools/jstack-report/examples/telemetry.csv \
  --audience both \
  --format both \
  --out-dir /tmp/jstack-rca-demo

# Scaffold your own custom incident/RCA format
uv run --project tools/jstack-report jstack-report init-format \
  --name my-client-rca \
  --audience external \
  --organization "My Org" \
  --out .jstack/incident-formats/my-client-rca.json
```

### 4. Database Design (PostgreSQL, MySQL, SQL Server, and Others)
- **[`/database-design`](./skills/database-design/SKILL.md)** (`playbooks/database-design.md`): Access-pattern-first schema modeling, indexing, real execution-plan verification, and zero-downtime expand-and-contract migrations with dedicated engine references:
  - [PostgreSQL](./skills/database-design/references/postgres.md)
  - [MySQL / MariaDB (InnoDB)](./skills/database-design/references/mysql.md)
  - [Microsoft SQL Server](./skills/database-design/references/sqlserver.md)
  - [Other Engines (SQLite, ClickHouse, DynamoDB, Redis)](./skills/database-design/references/other-engines.md)

### 5. Full-Lifecycle Infrastructure Skills & Playbooks
- **[`/infra-architect`](./skills/infra-architect/SKILL.md)** (`playbooks/infra-design.md`): Cloud/VPC/network topology, failure-mode matrices, IAM boundaries, HA/DR (RPO/RTO), observability, and FinOps cost modeling.
- **`playbooks/infra-develop.md`**: Idempotent IaC development (Terraform/OpenTofu, Kubernetes/Helm, Ansible, Docker, CI/CD) with lint, plan/diff review, and rollback documentation.
- **[`/infra-troubleshoot`](./skills/infra-troubleshoot/SKILL.md)** (`playbooks/infra-troubleshoot.md`): USE & RED diagnostics across Linux/OS, DNS/TLS/networking, Kubernetes/containers, storage, and distributed systems.
- **[`/infra-maintain`](./skills/infra-maintain/SKILL.md)** (`playbooks/infra-maintain.md`): Day-2 upgrades, patching, cert/secret rotation, backup/DR drills, and canary-bounded fleet waves.
- **Lazy-Loaded Vendor Playbooks (`skills/tometo-mode/playbooks/vendors/`):** Kept out of `skills/` so they never clutter the skill catalog or eat startup context — loaded by `/tometo-mode` only when relevant: [`aws`](./skills/tometo-mode/playbooks/vendors/aws.md), [`gcp`](./skills/tometo-mode/playbooks/vendors/gcp.md), [`azure`](./skills/tometo-mode/playbooks/vendors/azure.md), [`kubernetes`](./skills/tometo-mode/playbooks/vendors/kubernetes.md), [`terraform`](./skills/tometo-mode/playbooks/vendors/terraform.md), [`proxmox-baremetal`](./skills/tometo-mode/playbooks/vendors/proxmox-baremetal.md).

### 6. Infrastructure Principles
Alongside all 24 core principles inherited from `pstack`, `jstack` adds:
- [`principle-blast-radius-first`](./skills/principle-blast-radius-first/SKILL.md)
- [`principle-reversibility-and-rollback`](./skills/principle-reversibility-and-rollback/SKILL.md)
- [`principle-evidence-over-intuition`](./skills/principle-evidence-over-intuition/SKILL.md)

## Install

### 1. Install the Skills

```bash
# Install into any Agent Skills-compatible harness (Claude Code, Codex, Antigravity, OpenCode, Pi, etc.)
npx skills add jack2000-dev/jstack

# Or install as an Antigravity plugin (invoked as /jstack:<name>)
agy plugin install https://github.com/jack2000-dev/jstack
```

### 2. Install the `jstack-report` CLI (`polars` + `pdf_oxide`)

`npx skills` installs the Markdown skills under `skills/`. To generate styled PDF/Markdown RCA reports from any repo without cloning `jstack`, install the report CLI globally with `uv`:

```bash
uv tool install "git+https://github.com/jack2000-dev/jstack.git#subdirectory=tools/jstack-report"
```

(If you cloned this repo locally, you can also run `uv run --project tools/jstack-report jstack-report ...` directly.)

### 3. Configure Models & Start Using `/tometo-mode`

1. Run `/setup-jstack` once to pick your reasoning budget and per-role models.
2. Start any infrastructure or engineering task with `/tometo-mode`. Type `/tometo-help` anytime for guidance.

## Example Prompts

```text
# Active outage triage (spawns 3-4 parallel read-only scouts + AWS/K8s vendor playbooks)
/tometo-mode checkout-api 5xx jumped to 8% in us-east-1 EKS after the 14:00Z deploy. Triage read-only first and rank the lowest-blast-radius mitigations with rollback commands.

# Design your own incident response / RCA format
/tometo-mode design a custom incident response and client RCA format for our FinTech team with P0-P3 severities, 15m P0 comms cadence, and strict redaction of internal hostnames and account IDs.

# Generate Internal Google SRE Postmortem + Client-Facing PDF RCA via polars & pdf_oxide
/tometo-mode generate both an internal Google SRE blameless postmortem and a sanitized client PDF report from .jstack/incidents/INC-2026-042/ using polars and pdf_oxide.

# Database design & zero-downtime migration
/tometo-mode design a multi-tenant ledger schema in PostgreSQL 17 for 200M rows/year, verify index coverage with EXPLAIN, and write an expand-and-contract zero-downtime migration plan.

# Infrastructure architecture & IaC (lazy-loads Terraform + GCP/AWS vendor playbooks)
/tometo-mode design a multi-AZ Terraform setup on AWS for our event ingestion pipeline with RPO < 5m, RTO < 15m, least-privilege IAM, and a monthly cost estimate.
```

## Development & Verification

```bash
# Run the polars + pdf_oxide report engine test suite
uv run --project tools/jstack-report --extra dev pytest

# Validate all skills, frontmatter, Codex policies, playbooks, principles, and links
python3 scripts/validate_jstack.py
```

## Attribution

`jstack` is built on [`pstack`](https://github.com/backnotprop/pstack) by Lauren Tan (`@poteto`), licensed under the MIT License. See [`LICENSE`](./LICENSE).
