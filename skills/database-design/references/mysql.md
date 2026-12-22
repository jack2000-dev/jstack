# MySQL / MariaDB (InnoDB) Design & Operations Reference

## Schema & Types
- **Clustered Primary Key:** InnoDB stores table rows inside the primary key B+Tree, and *every* secondary index stores a copy of the primary key as its row pointer. Keep the PK narrow and monotonically increasing (`BIGINT UNSIGNED AUTO_INCREMENT` or binary UUIDv7 `BINARY(16)`). Avoid wide `CHAR(36)` UUIDv4 PKs.
- **Charset & Collation:** Default to `utf8mb4` and `utf8mb4_0900_ai_ci` (MySQL 8.0+). Never use legacy `utf8` (`utf8mb3`).
- **Timestamps:** Use `DATETIME(6)` (UTC) or `TIMESTAMP(6)` (beware 2038 limit on 32-bit `TIMESTAMP` in older versions).
- **Boolean / Flags:** `TINYINT(1)` or `ENUM` only for truly static sets; prefer lookup tables or `VARCHAR` + `CHECK` (MySQL 8.0.16+) when values evolve.

## Indexing & Query Plans
- **Leftmost prefix rule:** Composite index `(a, b, c)` serves `(a)`, `(a, b)`, `(a, b, c)` — put equality columns first, range/sort columns last.
- **Covering indexes:** InnoDB secondary indexes implicitly include the PK at the tail; adding extra columns can turn lookups into `Using index` (covering) and avoid primary-key double lookups.
- **Verification:** Use `EXPLAIN ANALYZE` (MySQL 8.0.18+) and `EXPLAIN FORMAT=TREE` / `JSON`. Watch for `type: ALL`, `Using filesort`, `Using temporary`, and high `rows` examined.

## Locking & Zero-Downtime Migrations
- **Online DDL:** Explicitly specify `ALGORITHM=INSTANT` (MySQL 8.0+ for adding columns) or `ALGORITHM=INPLACE, LOCK=NONE` so MySQL fails fast instead of silently falling back to `COPY` + table lock.
- **Large table changes:** Use `gh-ost` or `pt-online-schema-change` for operations that require table rebuilds on high-traffic tables, throttling on replication lag.
- **Gap & Next-Key Locks:** Default `REPEATABLE READ` isolation acquires gap locks that cause deadlocks under high concurrent `INSERT ... ON DUPLICATE KEY UPDATE` or range updates. Consider `READ COMMITTED` where application semantics allow, and always inspect `SHOW ENGINE INNODB STATUS` for deadlock graphs.

## Operations & HA
- **Buffer Pool:** Size `innodb_buffer_pool_size` to ~70–80% of dedicated host RAM; keep hot working set + indexes resident.
- **Replication:** Use GTID-based replication (`gtid_mode=ON`), `binlog_format=ROW`, and monitor `Seconds_Behind_Source` / Group Replication / InnoDB Cluster flow control.
- **Connection Pooling:** Use ProxySQL or app-level pools; keep `max_connections` bounded to avoid thread-scheduling thrash.
