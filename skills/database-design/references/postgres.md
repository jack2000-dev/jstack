# PostgreSQL Design & Operations Reference

## Schema & Types
- **Primary keys:** Prefer `bigint GENERATED ALWAYS AS IDENTITY` or time-ordered UUIDv7 (`uuid`) over random UUIDv4 on high-insert B-tree tables to avoid page splits and cache thrashing.
- **Timestamps:** Always use `timestamptz` (UTC), never `timestamp` without time zone.
- **Money / exact decimals:** Use `numeric(p, s)` or integer minor units (`bigint`), never `float`/`double precision`.
- **Strings:** Use `text` + `CHECK (char_length(col) <= N)` instead of `varchar(N)` (changing a `CHECK` constraint avoids table rewrites).
- **JSONB:** Great for semi-structured attributes; index hot keys with expression B-tree indexes or `GIN (col jsonb_path_ops)`. Don't dump core relational entities into a single JSONB blob.

## Indexing & Query Plans
- **Index types:** B-tree (default equality/range/sort), `GIN` (arrays, JSONB, full-text `tsvector`), `GiST` (ranges, PostGIS, exclusion constraints), `BRIN` (append-only time-series tables >100M rows).
- **Covering & partial indexes:** Use `CREATE INDEX CONCURRENTLY ... (a, b) INCLUDE (c) WHERE deleted_at IS NULL` to enable Index-Only Scans and shrink index footprint.
- **Verification:** Always run `EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)` and inspect `shared hit` vs `shared read`, `Rows Removed by Filter`, `Sort Method: external merge Disk`, and actual vs estimated rows.

## Locking & Zero-Downtime Migrations
- Always wrap migrations with safety timeouts:
  ```sql
  SET lock_timeout = '2s';
  SET statement_timeout = '30s';
  ```
- **Safe online operations (PG 11+):** `ADD COLUMN ... DEFAULT <const>` (metadata-only, no rewrite), `CREATE INDEX CONCURRENTLY`, `DROP INDEX CONCURRENTLY`, `ADD CONSTRAINT ... NOT VALID` followed by `VALIDATE CONSTRAINT` (`SHARE UPDATE EXCLUSIVE`, non-blocking for reads/writes).
- **Dangerous blocking operations:** `ALTER COLUMN TYPE` (usually `ACCESS EXCLUSIVE` + table rewrite), `ADD COLUMN ... DEFAULT volatile_expr()`, `CREATE INDEX` without `CONCURRENTLY`, `VACUUM FULL`.
- **Backfills:** Batch by primary key range (1k–10k rows per tx) with short sleeps to avoid replication lag and autovacuum starvation.

## Operations & HA
- **MVCC & Vacuum:** Monitor `n_dead_tup`, transaction ID wraparound (`age(datfrozenxid)`), and long-running `idle in transaction` sessions that block vacuum. Tune per-table `autovacuum_vacuum_scale_factor` on large hot tables.
- **Pooling:** Use PgBouncer (transaction pooling mode) in front of high-concurrency services; avoid session-level features (`PREPARE`, `LISTEN/NOTIFY`, session temp tables) on transaction-pooled connections.
- **Partitioning:** Declarative range partitioning by time (`PARTITION BY RANGE (created_at)`) when tables exceed ~50–100 GB or require instant `DROP TABLE` retention.
