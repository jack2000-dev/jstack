### Database design

**Design schemas, indexes, query paths, and zero-downtime migrations from real access patterns and engine internals—never generic ORM defaults.** Supports PostgreSQL, MySQL/InnoDB, SQL Server, and other engines (SQLite, ClickHouse, DynamoDB, Redis) via `/database-design`.

**Dispatch plan:**
- **Sub-agents:** None for one table or index. Otherwise up to 3 `tometo-agent` workers:
  1. **Schema & Workload Analyst** — models entities, access patterns, cardinality, growth projections, indexing, and engine-specific DDL.
  2. **Adversarial Migration & Performance Reviewer** (add 2–3 via `interrogate` or `arena` for high-traffic tables, sharding/partitioning, or production migrations) — checks lock acquisition, table rewrites, replication lag, and rollback safety.
- **Where:** Local/staging database instance for `EXPLAIN` / migration dry-runs; schema/migration files in an isolated worktree.
- **When:** Before writing application code or running any DDL against staging/prod.

**Steps:**
1. **Identify the engine, version, and workload profile.** Record engine (PostgreSQL, MySQL, SQL Server, or other), version, read/write ratio, expected row counts & growth rate, latency SLOs, consistency/isolation requirements, and multi-tenancy or compliance constraints.
2. **Enumerate access patterns before tables.** List the top queries (filters, joins, sort orders, aggregations, write patterns, retention/archival). Name the data shape and invariants first (**principle-model-the-domain**, **principle-foundational-thinking**).
3. **Design schema, constraints, and indexes.** Load the engine reference in `/database-design` (`postgres.md`, `mysql.md`, `sqlserver.md`, or `other-engines.md`). Choose exact data types, primary/surrogate keys, foreign keys, `CHECK`/unique constraints, composite/partial/covering indexes, and partitioning/archival strategy if table size warrants it.
4. **Verify query plans and lock behavior.** Run `EXPLAIN (ANALYZE, BUFFERS)` (Postgres), `EXPLAIN ANALYZE` (MySQL), or Actual Execution Plan / `SET STATISTICS IO, TIME ON` (SQL Server) against representative synthetic data when a local DB is available. Flag sequential scans, temp spills, or index bloat (**principle-prove-it-works**).
5. **Plan zero-downtime migration and rollback.** For any existing production table, use expand-and-contract: additive nullable/default-safe DDL -> batched backfill -> dual-write -> read cutover -> contract in a later release. Specify lock timeouts (`lock_timeout`, `statement_timeout`, `ALGORITHM=INPLACE/INSTANT`, `ONLINE = ON`) and the exact rollback script (**principle-reversibility-and-rollback**, **principle-blast-radius-first**).
6. **Review HA, backup, and operational readiness.** Confirm connection pooling, backup/PITR impact, replication lag bounds, and monitoring metrics.

**Reply:** target engine, access-pattern-to-index matrix, DDL/migration plan, lock/downtime risk assessment, rollback steps, and verification output.
