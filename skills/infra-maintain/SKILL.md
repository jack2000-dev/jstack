---
name: infra-maintain
description: Day-2 infrastructure maintenance workflows for upgrades, OS/DB patching, certificate and secret rotation, capacity planning, backup/restore drills, drift reconciliation, and safe deprecation using canary waves. Use for /infra-maintain.
disable-model-invocation: true
---

# Infrastructure Maintain

Execute Day-2 operations with zero surprise downtime: pre-flight health checks, verified backups, canary wave 1, bounded fleet rollout, and zero leftover drift.

## 1. Pre-Flight Gate (Mandatory)

Do not start maintenance until all four pass:
1. **Baseline health is green:** No active SEV1/SEV2 incidents or elevated error/latency alerts on the target system.
2. **Fresh backup/snapshot verified:** Confirm snapshot timestamp, PITR availability, or config backup — and confirm restore procedure works (**principle-reversibility-and-rollback**).
3. **Version & compatibility checked:** Verify skew limits (Kubernetes control plane vs kubelet, Postgres/MySQL minor vs major upgrade notes, Terraform provider breaking changes, Helm chart deprecations).
4. **Rollback & abort thresholds defined:** Name exact rollback commands and numeric abort criteria (e.g., error rate > 0.5%, p99 > 2x baseline, replication lag > 10s, pod CrashLoop).

## 2. Canary-First Rollout Cadence

1. **Staging / non-prod:** Apply, run smoke + real workload checks, confirm zero unexpected drift (`terraform plan` / `kubectl diff`).
2. **Canary Wave 1:** Single node, single AZ, or lowest-risk cluster. Pause for explicit human approval before production execution. Observe for full bake window.
3. **Bounded Fleet Waves:** Fan out via `/swarm` in capped waves (e.g., 10% -> 25% -> 50% -> 100%), verifying health gates between every wave (**principle-blast-radius-first**).
4. **Post-Maintenance Hygiene:** Rotate out old credentials/certs, remove deprecated resources (**principle-subtract-before-you-add**), verify zero IaC drift, and record maintenance evidence.

## 3. Covered Maintenance Domains

- **Certificate & Secret Rotation:** Dual-key / overlapping validity windows (add new -> deploy readers -> switch writers -> revoke old). Follow [`references/secrets.md`](references/secrets.md) for storage, delivery, rotation, and leaked secrets.
- **Backup & DR Drills:** Periodically restore into an isolated environment and verify row counts/checksums/app boot — a backup never restored is untested.
- **Capacity & Cost Hygiene:** Right-size over-provisioned nodes/RDS instances, prune orphaned volumes/snapshots/load balancers, tune autoscaling bounds.
