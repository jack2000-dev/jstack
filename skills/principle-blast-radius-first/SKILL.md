---
name: principle-blast-radius-first
description: Bound impact before touching any infrastructure, database, or production system. Read-only first, isolate failure domains, canary before fleet.
disable-model-invocation: true
---

# Blast Radius First

Before executing any command, migration, or rollout against shared or production infrastructure, explicitly quantify what can break and shrink the blast radius to the smallest possible unit.

## Rules

1. **Observe read-only first.** Never run a mutating command until you have verified the current state, target environment/context (`kubectl config current-context`, active AWS/GCP account, database host/name), and exact scope.
2. **Canary before fleet.** Test in local/staging first, then a single canary instance, zone, or small percentage of traffic before rolling out to the rest of the fleet.
3. **Isolate failure domains.** Avoid changes that simultaneously touch primary + replica, all availability zones, or both control plane and data plane.
4. **Cap concurrent mutations.** Bound parallelism and abort automatically when error rate, latency, or saturation crosses threshold.

## Anti-patterns

- Running `terraform apply` without reviewing the full plan diff for unexpected `destroy` or `replace` actions.
- Restarting all replicas or pods at once instead of a rolling restart with a `PodDisruptionBudget`.
- Applying an unbatched `UPDATE`/`DELETE` or blocking `ALTER TABLE` on a hot production table.
