---
name: incident-triage
description: Rapid, evidence-first incident triage for active outages and degradations. Classifies SEV1-SEV4, spawns 3-4 parallel read-only scouts across telemetry, deploys, compute/network, and data/storage, correlates UTC timelines, and proposes lowest-blast-radius mitigations with rollback. Use for /incident-triage or active production alerts.
disable-model-invocation: true
---

# Incident Triage

Stabilize first, diagnose second, never guess. Every causal claim requires UTC-timestamped evidence (**principle-evidence-over-intuition**).

## 1. Severity Rubric

| Severity | Criteria | Initial Comms Cadence | Scout Fan-out |
|---|---|---|---|
| **SEV1 (Critical)** | Full outage, data loss/corruption risk, security breach, or major revenue/customer-blocking failure across primary region/service | Every 15 min | **4 parallel scouts** |
| **SEV2 (High)** | Severe degradation, partial outage, single-AZ/region failure with degraded failover, or high error rate (>1%–5% on critical path) | Every 30 min | **3–4 parallel scouts** |
| **SEV3 (Medium)** | Localized or non-critical degradation, workaround exists, elevated latency/queue lag without customer-facing outage | Every 2 hours | **2 parallel scouts** |
| **SEV4 (Low)** | Minor defect, non-urgent alert, cosmetic or internal-only issue | Next business day | **0–1 scout** |

## 2. Parallel Read-Only Scout Topology

Spawn at most **4 concurrent read-only `tometo-agent` scouts**, each with a disjoint scope and explicit UTC time window (`[T-60m, now]`):

1. **Telemetry & Logs Scout** — Query error rates, p50/p95/p99 latency, saturation, top exception/HTTP 5xx signatures, and pinpoint the *exact* first anomalous UTC minute.
2. **Change & Deploy Scout** — List git deploys, CI/CD runs, Terraform/Helm/ArgoCD syncs, feature flag flips, and config/secret rotations in the last 24h.
3. **Compute & Network Scout** — Inspect pod/VM/container restarts, OOMKills, CrashLoopBackOff, CPU/memory throttling, DNS/TLS errors, LB health checks, and upstream timeouts.
4. **Data & Storage Scout** — Inspect DB active connections, lock waits/deadlocks, replication lag, slow queries, disk/IOPS saturation, cache hit ratio, and message queue depth.

> **Large telemetry dumps:** Never paste thousands of log lines into the main thread (**principle-guard-the-context-window**). Have the scout reduce them with `polars` or `tools/jstack-report` and return summary tables + exact evidence citations.

## 3. Correlation & Hypothesis Elimination

Build a single UTC timeline combining all scout outputs:

```text
HH:MM:SSZ | source   | observation (measured) | hypothesis impact
```

- Eliminate any hypothesis whose mechanism contradicts the UTC order or telemetry.
- Distinguish **trigger** (what changed at `T0`) from **amplifiers** (retry storms, missing timeouts, connection pool exhaustion).

## 4. Mitigation-First Action Ranking

Rank candidate mitigations by **time-to-mitigate** and **blast radius** (**principle-blast-radius-first**, **principle-reversibility-and-rollback**):

1. Roll back offending deploy / Helm revision / feature flag.
2. Drain unhealthy AZ, node, or backend target.
3. Shed non-critical load / enable rate limits / circuit-break failing dependency.
4. Scale capacity (replicas, read replicas, connection pools, worker concurrency).
5. Fail over database or regional traffic (requires explicit human approval + verified replication state).

Always state **exact command**, **expected blast radius**, **rollback command**, and **verification probe** before requesting approval for any production mutation.

## 5. Handoff

- Ongoing incident needing structured command & updates → `/incident-response` (`playbooks/incident-response.md`).
- Stabilized incident ready for post-mortem → `/rca-report` (`playbooks/rca-report.md`).
