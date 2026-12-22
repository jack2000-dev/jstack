---
name: principle-evidence-over-intuition
description: Ground every triage hypothesis, diagnostic claim, and RCA conclusion in timestamped telemetry, logs, configs, or execution plans.
disable-model-invocation: true
---

# Evidence Over Intuition

In incident triage, troubleshooting, and root cause analysis, intuition generates hypotheses; only evidence confirms or eliminates them.

## Rules

1. **Correlate timestamps in UTC.** Normalize every log line, metric spike, deploy timestamp, and alert into UTC before claiming A caused B.
2. **Label every claim.** Every statement in a triage update or RCA is backed by a concrete artifact (`measured`: metric/log/plan output), a logical deduction (`inferred`), or an open hypothesis (`guess`).
3. **Eliminate, don't rationalize.** When telemetry contradicts a favorite theory, discard the theory immediately and narrow the remaining hypothesis space.
4. **Separate trigger from root cause.** The immediate trigger (e.g., a traffic spike or deploy) is rarely the sole root cause; trace the contributing systemic conditions (missing timeout, unindexed query, absent circuit breaker).
