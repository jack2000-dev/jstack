---
name: infra-maintain
description: Planned maintenance, such as upgrades, OS and database patching, certificate and secret rotation, capacity changes, backup and restore drills, and drift clean-up, using a canary and then waves. Use for /infra-maintain.
disable-model-invocation: true
---

# Infrastructure maintain

## Before you start

All four, or do not start:

1. **Healthy now.** No open incident or raised error rate on the target.
2. **A way back.** A fresh backup or snapshot that has been restored at least once. Some upgrades cannot be undone, so say which step is the last safe one.
3. **Compatible.** Check supported version steps, breaking changes, and removed features in the vendor's official notes for both versions.
4. **Limits agreed.** The exact undo commands, and the numbers that stop the work, such as error rate, p99, or replication lag.

## Roll out

1. **Staging,** with a real workload check and no unexpected drift (`terraform plan`, `kubectl diff`).
2. **One canary** in production: a single node, zone, or the lowest-risk cluster. This needs approval. Watch it for the full agreed time.
3. **Waves,** for example 10%, 25%, 50%, then the rest. Check health between waves, and stop at the first limit crossed. For a fleet, use `/swarm`.
4. **Clean up** old credentials, snapshots, and versions. Confirm no drift, and save the evidence.

An independent agent checks the plan and the canary when the system is production.

## By type

- **Certificates and secrets:** add the new one, move readers, move writers, then revoke the old one. See [`references/secrets.md`](references/secrets.md), also for a leaked secret.
- **Backups:** restore into an isolated place, and check row counts, checksums, and that the application starts. A backup that was never restored is untested.
- **Capacity:** resize from p95 use. Remove volumes, snapshots, and load balancers that nothing uses, after proving it.

**Reply:** target and versions, the four checks, canary result, wave status, the way back, and proof of health afterwards.
