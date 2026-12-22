---
title: Database health check
client: Northwind Retail
type: Health check
date: 2026-12-22
author: Acme Infrastructure
status: warn
status_text: Action needed in 30 days
summary: |
  **Your database is healthy today, but it will run out of disk space in about six weeks.**
  We recommend adding storage before 20 January 2027. The work takes 30 minutes and needs no downtime.
---

## Where things stand

```kpis
Availability | 99.98% | target 99.9% | good
Typical response | 95 ms | was 610 ms in October | good
Disk used | 81% | alert level is 80% | warn
Last restore test | Never | recommended every quarter | bad
```

## What changed

Order searches are more than six times faster since the November tuning work.

```chart
title: Order search response time
unit: ms
data: response-times.csv
x: month
y: [before, after]
threshold: {value: 300, label: Agreed limit}
```

## How an order reaches the database

```flow
Shoppers -> Web store -> Order service -> Main database !warn
Order service -> Search cache
Main database -> Nightly backup !bad: not yet tested
```

> [!warning] A backup only helps if it can be restored. Yours has never been tested, so we do not yet know how long a recovery would take.

## What we recommend

```steps
Add 500 GB of storage | Prevents an outage in early February. No downtime. | by 20 January
Test a full restore | Proves the backup works and shows the real recovery time. | by 31 January
Repeat this check every quarter | Catches growth before it becomes urgent. | from April
```

| Option | Monthly cost | Lasts until |
| --- | ---: | --- |
| Add 500 GB | $58 | December 2027 |
| Add 1 TB | $115 | March 2029 |

We recommend **500 GB**. Growth is steady, and storage can be added again without downtime.
