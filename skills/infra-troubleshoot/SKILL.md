---
name: infra-troubleshoot
description: Find the cause of a host, network, DNS, TLS, storage, container, or Kubernetes fault that is not a live outage, one layer at a time and read-only first. Use for /infra-troubleshoot or debugging infrastructure.
disable-model-invocation: true
---

# Infrastructure troubleshoot

If users are affected now, `/incident-triage` sets the pace. For a database, use `/database-troubleshoot`.

1. **Bound it.** What fails, for whom, since when (UTC), and what still works?
2. **Look once, read-only.** The scripts in `../incident-triage/scripts/` cover a Linux host or a Kubernetes namespace in one run. For a timeout, disconnect, DNS failure, or packet loss, follow [`references/connectivity.md`](references/connectivity.md).
3. **Rule out layers.** Resources: utilization, saturation, errors. Services: rate, errors, duration. Easy to miss: inodes (`df -i`), CPU throttling, open-file limits, the previous container's log (`kubectl logs --previous`), and certificate expiry.
4. **Prove the cause** with one probe that would have come out differently if you were wrong. Never ship a guess.
5. **Fix it small,** with its undo, and add the alert or limit that would have caught it.

Add read-only scouts only when several layers are still open, one per layer.

**Reply:** symptom and start time, layers ruled out, the cause and the probe that proved it, the fix with its undo, and what will catch it next time.
