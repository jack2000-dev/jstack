---
name: slo
description: Define SLIs, SLOs, error budgets, and multi-window burn-rate alerts for a service, database, or data pipeline, then prove the alerts fire. Use for /slo, "set reliability targets", "what should we alert on", error budget math, or replacing noisy threshold alerts.
disable-model-invocation: true
---

# SLO

Turn "is it reliable enough?" into a number users would agree with, and an alert that fires only when that number is at risk.

## 1. Pick the SLI from the user's side

Write each SLI as `good events / valid events`, measured as close to the user as you can. One to three per service. CPU, memory, and pod counts are diagnostics, not SLIs.

| Workload | SLI |
|---|---|
| Request/response API | Non-5xx responses / all valid requests. Requests under the latency threshold / all valid requests |
| Data pipeline | Partitions landed before their deadline / partitions due (freshness). Rows passing checks / rows loaded (correctness) |
| Queue or worker | Jobs finished within the threshold / jobs enqueued |
| Database | Successful queries under the threshold / all queries, measured at the client |
| Backup | Restore drills that passed / restore drills due |

State what is excluded (health checks, load tests, client 4xx) and why.

## 2. Set the target from evidence

1. Measure the last 30 days first (**principle-explain-the-number**). A target the service has never met is a project, not an SLO.
2. Set it no tighter than the product of the hard dependencies' availability allows.
3. Set the SLO tighter than any client SLA, so you react before you breach the contract.
4. Have the service owner agree to it. An SLO nobody will slow down for is a dashboard.

Allowed downtime for a full outage over 30 days: 99% = 7.2 h, 99.5% = 3.6 h, 99.9% = 43.2 min, 99.95% = 21.6 min, 99.99% = 4.3 min.

## 3. Work out the budget

- `budget = 1 - target`
- `burn rate = observed error ratio / budget`. At 1x the budget lasts exactly the window.
- `budget left = 1 - (error ratio over the window / budget)`. Negative means the SLO is missed.
- `time to empty = budget left * window / current burn rate`

Agree the policy before the budget runs out: who stops risky changes, at what level, and who can override it.

## 4. Alert on burn rate

| Severity | Burn rate | Long window | Short window | 30-day budget spent |
|---|---|---|---|---|
| Page | 14.4x | 1h | 5m | 2% |
| Page | 6x | 6h | 30m | 5% |
| Ticket | 1x | 3d | 6h | 10% |

Both windows must exceed the rate. The long one proves it matters and the short one clears the alert soon after recovery. Every window an alert reads needs its own recording rule. A missing rule returns no data, and the alert silently never fires.

Low traffic breaks this table: at 10 requests an hour, one failure is a 10% error ratio. Use longer windows, synthetic traffic, or a count-based alert.

Load [`references/prometheus.md`](references/prometheus.md) for working rules and tests. On another stack (Datadog, CloudWatch, Cloud Monitoring, Azure Monitor), keep the table and use its native SLO feature.

## 5. Prove the alert fires

An alert that has never fired is a guess (**principle-prove-it-works**). Feed synthetic series through `promtool test rules`, or inject errors in staging. Show a breach that fires, a healthy series that stays quiet, and total loss of telemetry that is caught by a separate alert.

Every paging alert links to a runbook. Write it with `/runbook`.

**Reply:** each SLI with its query and exclusions, 30-day baseline, target and who agreed to it, budget in minutes or events, alert rules, test output, and the runbook link for each page.
