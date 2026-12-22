### Infra maintain

**Execute Day-2 infrastructure operations—upgrades, OS/DB patching, cert/secret rotation, capacity scaling, backup/DR drills, and drift reconciliation—safely via canary waves.**

**Dispatch plan:**
- **Sub-agents:** 1 canary planner/verifier; for multi-cluster or fleet operations, fan out via `swarm` in bounded waves **only after** canary wave 1 passes soak checks.
- **Where:** Staging first, then Canary Wave 1 (single node/zone/cluster), then bounded production waves. Pause for explicit human approval before production waves.
- **When:** Inside approved maintenance windows or low-traffic periods with freeze checks passed.

**Steps:**
1. **Pre-flight & safety checks.** Verify current cluster/system health, active alerts (abort if degraded), maintenance window, PDBs/quorum health, and fresh verified backups/snapshots (**principle-blast-radius-first**, **principle-reversibility-and-rollback**).
2. **Review changelog and breaking changes.** Check version skew policies (e.g., Kubernetes N-1/N-2, Postgres major vs minor, Terraform provider deprecations) and drift (`terraform plan` / `kubectl diff`).
3. **Runbook & rollback verification.** Write exact forward and rollback steps, bake time, and automatic abort criteria (error rate, latency, replication lag, pod readiness).
4. **Execute in staging, then Canary Wave 1.** Run `/infra-maintain` checks on canary, observe for the full bake window, and verify real health probes (**principle-prove-it-works**).
5. **Roll out remaining waves.** Proceed wave-by-wave (bounded parallelism), halting immediately if any abort criterion trips.
6. **Post-maintenance verification & cleanup.** Confirm zero drift, clean up temporary snapshots/old secrets/deprecated resources (**principle-subtract-before-you-add**), and log maintenance evidence.

**Reply:** maintenance target, pre-flight & backup verification, canary results, rollout status/plan, rollback path, and post-maintenance health proof.
