---
name: database-design
description: Design schemas, indexes, queries, partitioning, and zero-downtime migrations for PostgreSQL, MySQL, SQL Server, and other engines, from real access patterns. Use for /database-design or any schema, index, or migration work.
disable-model-invocation: true
---

# Database design

For a live problem, use `/database-troubleshoot`.

Read the guide for the engine before writing DDL: [PostgreSQL](references/postgres.md), [MySQL and MariaDB](references/mysql.md), [SQL Server](references/sqlserver.md), [SQLite, ClickHouse, DynamoDB, Redis](references/other-engines.md). Check syntax, limits, and online DDL support in the official documentation for the version in use, and link it.

1. **Profile the workload.** Engine and version, reads against writes, rows now and in two years, latency target, isolation, tenants, and retention.
2. **List the top 5 to 10 queries before any table.** Every table and index must serve one of them.
3. **Design the tables.** Normalize, and denormalize only for a measured hot read. Use exact types: no floating-point money, no timestamps without a time zone. Put rules in the database with `NOT NULL`, `UNIQUE`, `CHECK`, and foreign keys.
4. **Design the indexes.** Equality columns first, then range and sort. Use partial or filtered indexes for rare states. Remove redundant ones, because each slows writes.
5. **Prove it** with the measured plan on local or staging data of realistic size and spread.
6. **Migrate without downtime.** Expand, backfill in batches, write both, switch reads, and contract in a later release. Set a lock timeout, use the online form, and write the undo for each step. A production run needs approval.
7. **Check around it:** pooling, replica lag, backups, and what to watch.

For a very busy table, sharding, or a risky production migration, have one independent agent review locks, rewrites, and the undo.

**Reply:** engine, queries matched to indexes, the DDL and migration steps, lock and downtime risk, the undo, and proof from the plan.
