# Other Database Engines Reference (SQLite, ClickHouse, DynamoDB, Redis)

## SQLite (Embedded / Edge / Local-First)
- **Concurrency:** Enable `PRAGMA journal_mode = WAL;`, `PRAGMA synchronous = NORMAL;`, `PRAGMA busy_timeout = 5000;`, and `PRAGMA foreign_keys = ON;` on every connection.
- **Types:** Use `STRICT` tables (SQLite 3.37+) to enforce column types instead of dynamic affinity.
- **Limits:** Single writer at a time — keep write transactions short, batch bulk inserts in a single transaction, and avoid network filesystems (NFS/SMB) for SQLite files.

## ClickHouse (OLAP / Telemetry / Logs / Analytics)
- **Engine:** Default to `MergeTree` / `ReplacingMergeTree` / `SummingMergeTree` (or `ReplicatedMergeTree` in clusters).
- **ORDER BY (Sorting Key):** The primary performance lever. Order from lowest-cardinality filter columns to highest-cardinality filter columns, ending with timestamp. Partition (`PARTITION BY toYYYYMM(ts)`) coarsely (dozens/hundreds of partitions, never thousands — avoid "too many parts").
- **Inserts:** Never send single-row inserts at high QPS; batch 10k–100k rows per insert or use `async_insert`.
- **Mutations:** Avoid frequent `ALTER TABLE UPDATE/DELETE` (heavy background rewrites); model immutable append-only events or `ReplacingMergeTree` with version columns.

## Amazon DynamoDB (Key-Value / Document NoSQL)
- **Access-pattern first:** Design Partition Key (PK) and Sort Key (SK) strictly from known query patterns; ensure high-cardinality PKs to prevent hot partitions (1,000 WCU / 3,000 RCU per partition).
- **Single-table vs multi-table:** Use single-table design only when co-located joins via one `Query` matter and the team can maintain it; otherwise keep clean entity tables.
- **GSIs & Streams:** Remember GSIs are eventually consistent and can throttle base table writes if under-provisioned. Use DynamoDB TTL for free expiration and Streams + Lambda/Pipes for async projections.

## Redis / Valkey (Cache / Ephemeral State / Rate Limiting)
- **Memory & Eviction:** Always set `maxmemory` and an explicit `maxmemory-policy` (`allkeys-lru` / `allkeys-lfu` for caches, `noeviction` for queues/state). Always attach TTLs to cache keys.
- **Hot Keys & Blocking:** Never run `KEYS *` in production (use `SCAN` with bounded `COUNT`). Avoid giant hashes/lists/sets (>100k elements) that stall the single-threaded event loop during `DEL` (use `UNLINK`).
- **Consistency:** Treat Redis as a cache or coordinated ephemeral store unless durability (AOF `everysec`, replication, Sentinel/Cluster) is explicitly architected and failover-tested.
