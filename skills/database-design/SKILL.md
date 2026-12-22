---
name: database-design
description: Production database architecture, schema modeling, indexing, query-plan tuning, partitioning, high availability, and zero-downtime migrations across PostgreSQL, MySQL, SQL Server, and other engines (SQLite, ClickHouse, DynamoDB, Redis). Use for /database-design or any schema/query/migration work.
disable-model-invocation: true
---

# Database Design

Design schemas, indexes, and migrations from concrete access patterns, cardinality, and engine internals — never generic ORM defaults.

## Engine Reference Guides

Load the reference file for the target engine before writing DDL or migration plans:
- **PostgreSQL:** [`references/postgres.md`](references/postgres.md)
- **MySQL / MariaDB (InnoDB):** [`references/mysql.md`](references/mysql.md)
- **Microsoft SQL Server:** [`references/sqlserver.md`](references/sqlserver.md)
- For any engine, check version-specific syntax, limits, and online-DDL support in its official documentation, and link the page. For a live problem, use `/database-troubleshoot`.
- **Other Engines (SQLite, ClickHouse, DynamoDB, Redis):** [`references/other-engines.md`](references/other-engines.md)

## Workflow

1. **Profile the workload first.** Capture engine + version, read/write ratio, expected row counts (today & 24-month projection), p99 latency SLO, consistency/isolation level, multi-tenancy model, and retention/archival policy.
2. **List access patterns before drawing tables.** Write down the top 5–10 queries (`WHERE`, `JOIN`, `ORDER BY`, `GROUP BY`, write/upsert cadence). Every table and index must trace to a named access pattern (**principle-model-the-domain**).
3. **Design the physical schema.**
   - Normalize to 3NF by default; denormalize only for a measured read hot path with an explicit consistency strategy.
   - Choose exact types (avoid oversized `VARCHAR`, floating-point money, or naive timezone-less timestamps).
   - Enforce invariants in the database (`NOT NULL`, `UNIQUE`, `CHECK`, foreign keys, exclusion constraints) so illegal states are unrepresentable (**principle-type-system-discipline**).
4. **Design indexes with selectivity and write amplification in mind.**
   - Order composite index columns by equality predicates first, then range/sort predicates (and respect engine-specific rules like InnoDB clustered PKs or Postgres `INCLUDE` covering indexes).
   - Use partial/filtered indexes for sparse states (e.g., `WHERE status = 'pending'`).
   - Audit redundant indexes that hurt `INSERT`/`UPDATE` throughput and vacuum/compaction.
5. **Prove with real execution plans.** Whenever a local or staging DB is reachable, seed representative cardinality and run `EXPLAIN (ANALYZE, BUFFERS)` (Postgres), `EXPLAIN ANALYZE` (MySQL), or Actual Execution Plan / `SET STATISTICS IO, TIME ON` (SQL Server) (**principle-prove-it-works**).
6. **Plan zero-downtime migrations (expand-and-contract).**
   - Never run blocking `ALTER TABLE` or unbatched `UPDATE` on hot production tables without explicit lock timeouts and online DDL syntax.
   - Always include an explicit **Rollback** plan (**principle-reversibility-and-rollback**, **principle-blast-radius-first**).
   - Sequence multi-step migrations into independently deployable, verifiable PRs (**principle-sequence-verifiable-units**).
7. **Check HA, pooling, and observability.** Verify connection pooling (PgBouncer/ProxySQL/app pool), replication lag impact, backup/PITR compatibility, and key health metrics (locks, dead tuples/fragmentation, buffer hit ratio, slow queries).
