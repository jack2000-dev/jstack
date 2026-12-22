# Cost gate

Production costs real money every month, so every design and change states its price before it exists.

## When it applies

Anything that creates, resizes, replicates, or retains something billed: compute, storage, databases, network paths, logs, warehouse queries, backfills, SaaS seats, and AI calls.

## Estimate before you build

1. **Start from the current bill.** Read the real cost of what exists from the billing export or cost tool. Without access, ask for the number or say it is unknown.
2. **Price the change** from the vendor's official pricing page or calculator, for the actual region, today. Link it with the date. If `infracost` is installed, run it on the Terraform plan.
3. **Show the inputs.** Hours, GB, requests, and growth. A total with no inputs cannot be checked. Give a range when usage is uncertain.
4. **Look for the parts people miss:** traffic between zones, regions, and out to the internet; NAT processing; log and metric ingestion; snapshots and old backups; idle replicas and staging left on; per-query scans; support plans; and both systems running during a migration.
5. **Give the cheaper option,** and what is lost by choosing it. Often it is a smaller size, a schedule, shorter retention, or not building it.

| Item | Today per month | After per month | One-off | Assumption |
|---|---:|---:|---:|---|

## Limit

Ask before going ahead when the change adds more than the limit in the client's memory. With no limit set, ask before **any** recurring increase in production, and for a one-off job above $50. Never commit to reserved capacity or a contract without approval.

Cost never outranks safety. Do not cut backups, a replica that an SLO depends on, or audit logs to save money without saying so and getting a yes.

## Build it so it stays cheap

- Tag owner, environment, client, and purpose. Untagged spend has no owner.
- Give temporary resources an end date, and remove them in the same task when you can.
- Set a budget alert and a hard cap wherever the platform supports one: autoscaling maximum, query bytes limit, log retention.
- After a week, compare the real cost with the estimate, and explain a gap over 20% (**principle-explain-the-number**).

## Lower an existing bill

1. Rank the last 30 to 90 days by service, then by resource. Work on the top few only.
2. Delete what nobody uses. Prove it with access logs or metrics over a full business cycle.
3. Turn off what is idle on a schedule. Then resize from p95 use, not the average. Then fix the design: retention, storage class, queries, traffic paths.
4. Buy commitments last, and only for what is left running.

**Reply:** monthly saving or increase, one-off cost, risk, effort, and the source of each price. Rank savings by money per unit of risk.
