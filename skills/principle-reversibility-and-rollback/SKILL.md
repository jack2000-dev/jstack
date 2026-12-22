---
name: principle-reversibility-and-rollback
description: Name and verify the rollback path before applying any infrastructure, configuration, or database change.
disable-model-invocation: true
---

# Reversibility and Rollback

Never execute a forward infrastructure or schema change without first documenting how to undo it cleanly and verifying that the undo path actually works.

## Rules

1. **Write the rollback before the apply.** Every change plan, PR, and runbook step must include an explicit `Rollback` section with exact commands or steps.
2. **Prefer expand-and-contract over destructive edits.** For databases and APIs, add new columns/tables/endpoints first, backfill and dual-write, cut over reads, and drop old structures in a separate later release.
3. **Verify backups and snapshots before high-risk operations.** A backup that has not been restore-tested is not a backup. Verify PITR/snapshot availability before upgrades or destructive maintenance.
4. **Distinguish reversible from one-way doors.** Flag one-way doors (data deletion, table drops, stateful volume teardown, DNS TTL mistakes, external client communications) and pause for explicit human approval.
