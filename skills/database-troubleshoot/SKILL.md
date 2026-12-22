---
name: database-troubleshoot
description: Find and fix a live database problem on any engine, such as slowness, blocking, exhausted connections, a full disk, replication lag, or a query that suddenly got slower. Read-only first, based on the vendor's official documentation. Use for /database-troubleshoot, "the database is slow", locks, deadlocks, timeouts, or high database CPU.
disable-model-invocation: true
---

# Database troubleshoot

A database is slow because sessions are **working** or because they are **waiting**. Find out which first. It decides everything after.

If users are affected now, `/incident-triage` sets the pace and the approval rules. This skill supplies the database part.

## 1. Know what you are on

Engine, exact version, managed or self-run, primary or replica, and whether it is production. Managed services block some commands and add their own tools, such as Performance Insights or Query Store. Confirm the database name before the first query.

## 2. Snapshot

| Engine | Script |
|---|---|
| PostgreSQL 13+ | [`scripts/snapshot-postgres.sql`](scripts/snapshot-postgres.sql) |
| PostgreSQL 13+ in pgAdmin or another GUI | [`scripts/snapshot-postgres-gui.sql`](scripts/snapshot-postgres-gui.sql), one query with one result |
| MySQL 8.0.22+ | [`scripts/snapshot-mysql.sql`](scripts/snapshot-mysql.sql) |
| SQL Server 2017+ | [`scripts/snapshot-sqlserver.sql`](scripts/snapshot-sqlserver.sql) |

For any other engine or version, take these eight questions to its official documentation and write the read-only query for each: how many connections against the limit, what is running and for how long, what each session waits for, who blocks whom, oldest open transaction, replication delay, space left, and the most expensive statements.

Run it twice, a minute apart. Counters since startup mean little until you see them move. Save both outputs, because a restart erases them.

## 3. Read it

| You see | Likely | Check next | Quick relief, needs approval | Lasting fix |
|---|---|---|---|---|
| Many sessions waiting on one | Blocking | The root blocker: what it runs, or whether it sits idle in an open transaction | End the root blocker only | Shorter transactions, idle-in-transaction timeout, consistent lock order |
| A schema change waiting, and everything behind it | DDL lock queue | Oldest transaction on that table | Cancel the schema change | Lock timeout and retry, online DDL |
| Connections near the limit, mostly idle | Pool too large, or leaked connections | Count by application and host | Restart or scale down the leaking client | A pooler, and pool sizes that add up to less than the limit |
| CPU high, few waits | A costly or too frequent query | Top statements now against a normal hour | Switch off the caller | Index or rewrite, through `database-design` |
| One query suddenly slow, same data | Plan change | The plan now against before, stale statistics, parameter values | Refresh statistics, or pin the old plan | Better index, plan management |
| Waiting on disk reads | Cache too small, or large scans | Cache hit rate, scans on big tables, provider I/O limits | Stop the scan, or raise I/O | Index, memory, archive |
| Disk filling | Log kept by a dead replica or slot, a long transaction, temp files, or growth | What is growing, and what holds it | Free the holder, or add disk | Alerts, retention, slot limits |
| Replica behind | Heavy write, a long query on the replica, or slow apply | Lag trend, apply errors | Send reads to the primary if it has room | Smaller batches, parallel apply |
| Deadlocks rising | Two code paths lock in opposite order | The deadlock report | Retry in the application | One lock order, shorter transactions |
| Healthy database, slow application | Network, pool wait, or many small queries | Time inside the database against time in the application | | Fix it there |

Each row is a lead, not a verdict. Confirm the mechanism with one more observation before you act on it (**principle-evidence-over-intuition**).

## 4. Look at the query

Use the plain plan first. The version that measures (`EXPLAIN ANALYZE`, actual execution plan) runs the query, so in production it needs approval, a time limit, and never a statement that writes. Compare estimated with actual rows. A large gap usually explains the bad plan.

## 5. Act

Propose one change at a time, with the exact command, its effect, its undo, and the number that should move.

Before you suggest any of these, say what it costs:

- **Ending a session** rolls its work back. That can take as long as the work did, and it holds locks until it is done. Cancel the query before you end the session. Never kill the server process from the operating system.
- **Restarting** empties the cache, starts recovery, and erases the evidence. It is a last resort.
- **Building an index** on a live table needs the online form, free disk, and a quiet hour.
- **Changing a setting** may need a restart, or may apply to every session at once.
- **Deleting log files by hand** (`pg_wal`, `ib_logfile`, binary logs, `.ldf`) destroys the database or its recovery. Never do it. Remove what holds them instead.
- **Failover** can lose the writes the replica has not received. State the lag first.

## 6. Prove it and prevent it

Watch the same number the users felt, through one busy period. Then add what would have caught it earlier: a timeout, a limit, or an alert with `/slo`.

## Sources

Use the page for the version in use, link it, and prefer it over blogs and over your memory.

| Engine | Official documentation |
|---|---|
| PostgreSQL | postgresql.org/docs |
| MySQL | dev.mysql.com/doc |
| MariaDB | mariadb.com/docs |
| SQL Server, Azure SQL | learn.microsoft.com/sql |
| Oracle | docs.oracle.com/en/database |
| MongoDB | mongodb.com/docs |
| Redis | redis.io/docs |
| ClickHouse | clickhouse.com/docs |
| Managed services | the provider's own database documentation, which overrides the engine's on limits and permissions |

**Reply:** what users feel, working or waiting, the cause with its evidence, what was ruled out, the change you recommend with its undo, how you will know it worked, and the lasting fix.
