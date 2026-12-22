### Progressive delivery

**Take a merged, built change to production in steps, stop on bad evidence, and prove the new version is the one serving.** `shipping` ends when a PR lands. This starts there. Use it to run a release, or to design the pipeline that runs them.

**Dispatch plan:**
- **Sub-agents:** 1 read-only release verifier that did not write the change. Add 1 read-only scout per extra region or cluster, 4 at most.
- **Where:** Staging, then a canary, then the rest of production.
- **When:** After merge. Never during an active incident unless the release is the mitigation.

**Steps:**
1. **Name what ships.** Record the immutable artifact (image digest, chart version, or commit), the revision now live, and the diff between them, including config, secrets, and migrations. Promote the same artifact through every environment. Never rebuild it per environment.
2. **Check that old and new can run together.** A rollout runs both at once, and a rollback returns to the old one. Schema changes must be additive in this release and destructive only after the old version is retired (`database-design`). If rollback would break on new data, say so now: that release needs a forward-fix plan.
3. **Choose the strategy.**

   | Strategy | Use when | Watch for |
   |---|---|---|
   | Rolling | Stateless, low risk | No traffic control, and rollback takes as long as rollout |
   | Canary | Enough traffic to compare versions | Too little traffic proves nothing |
   | Blue/green | Slow warm-up, or an instant switch is needed | Double capacity, and both sides share the database |
   | Feature flag | Risk is in the behavior, not the deploy | Stale flags |
   | Recreate | Versions cannot coexist | Downtime, so schedule it |

4. **Write the gates before starting.** For each step: traffic share, bake time, the metrics, and numeric abort limits. Compare the canary with the old version over the same minutes, not with last week. Use the SLO burn rate where one exists (`/slo`). Missing or inconclusive data is a stop, not a pass.
5. **Rehearse in staging, including the rollback.** Time the rollback (**principle-reversibility-and-rollback**).
6. **Pause for approval.** Show the artifact, diff, strategy, gates, blast radius, and rollback command. Proceed to production only on an explicit yes.
7. **Release in steps.** At each one, wait out the bake time and check the gate. When a limit trips, roll back first and investigate after.
8. **Prove it is live.** A deploy command that exits 0 is not proof. Read the running digest or version from the serving instances, confirm it matches step 1, confirm traffic reaches it, and exercise one real user path. A shallow `/ping` does not count (**principle-prove-it-works**).
9. **Close out.** Watch one full bake window at 100%, mark the deploy on dashboards, and remove the old version, canary resources, and spent flags.

**GitOps (Argo CD, Flux):**
- Git is the deploy interface. Roll back by reverting the commit. A manual `kubectl` change is undone by self-heal, and with auto-sync on, Argo CD refuses `argocd app rollback`.
- `prune` deletes whatever leaves Git. Review the diff for deletions, and protect stateful resources from pruning.
- `Synced` means the manifests match, not that the app works. Check health and the running digest as well.
- In an emergency, suspend sync, mitigate, then bring Git in line before resuming.

**Pipeline design:** build once, scan, and sign. Use short-lived OIDC credentials, a protected production environment with named approvers, one deploy at a time per environment, and automatic rollback on a tripped gate. Test the pipeline by shipping a deliberately broken release to staging.

**Reply:** artifact and previous revision, strategy, each gate with its measured result, proof of the serving version, rollback command and rehearsed time, and what is left to clean up.
