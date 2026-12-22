### Incident triage

**You are the Incident Commander. Stabilize first, diagnose second, never guess.** Spawn **3–4 parallel read-only scouts** with disjoint scopes so you collapse the problem space in minutes instead of serially reading logs.

**Dispatch plan:**
- **Sub-agents:** 3–4 parallel read-only `tometo-agent` scouts:
  1. **Telemetry & Logs Scout** — error rates, latency percentiles (p50/p95/p99), saturation, first anomalous UTC timestamp, top error signatures.
  2. **Change & Deploy Scout** — recent commits, CI/CD deploys, feature flags, Terraform/Helm/config changes in the last 24h.
  3. **Compute & Network Scout** — pod/node/VM health, OOMKills, restarts, DNS, TLS, load balancer 5xx/timeouts, upstream health.
  4. **Data & Storage Scout** — database connections, locks, replication lag, slow queries, disk/IOPS, cache hit ratio, queue depth.
- **Where:** Read-only production telemetry/logs/control planes. Never mutate production during triage without explicit human approval.
- **When:** Immediately upon alert or outage report. Time-box initial scout sweep to 3–5 minutes; prioritize mitigation over deep root-causing while customer impact is ongoing.

**Steps:**
1. **Classify severity and blast radius.** Assign SEV1–SEV4 using `/incident-triage`, record UTC start/detection timestamps, affected services, and user-facing symptoms.
2. **Fan out 3–4 read-only scouts in parallel.** Give each scout its exact scope, time window (UTC), and instruction to return timestamped evidence only (no speculation).
3. **Correlate and binary-search hypotheses.** Merge scout outputs on a single UTC timeline (use `polars` via `tools/jstack-report` if log/metric files are large — **principle-guard-the-context-window**). Eliminate every hypothesis contradicted by telemetry (**principle-evidence-over-intuition**).
4. **Propose immediate mitigation (with rollback).** Rank options by fastest time-to-mitigate and lowest blast radius: rollback bad deploy, toggle feature flag, drain unhealthy zone/node, shed load, scale pool/replicas, fail over read replica. State exact blast radius and rollback command before requesting approval to execute (**principle-blast-radius-first**, **principle-reversibility-and-rollback**).
5. **Verify stabilization.** After mitigation is applied, confirm error rate, latency, and saturation return to baseline on the same telemetry surface (**principle-prove-it-works**).
6. **Hand off cleanly.** If the incident is ongoing or requires structured comms, transition to `playbooks/incident-response.md`. Once stable, transition to `playbooks/rca-report.md`.

**Reply:** severity, blast radius, UTC timeline of key signals, eliminated vs surviving hypotheses (with evidence), recommended mitigation + rollback, and next handoff.
