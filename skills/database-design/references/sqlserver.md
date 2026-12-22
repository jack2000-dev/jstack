# Microsoft SQL Server Design & Operations Reference

## Schema & Types
- **Clustered Index:** Choose a narrow, unique, static, ever-increasing clustered key (`BIGINT IDENTITY(1,1)` or `DATETIME2` + tie-breaker). Every nonclustered index includes the clustered key as its locator. Avoid random `UNIQUEIDENTIFIER` (`NEWID()`) as a clustered key (causes heavy page fragmentation); if GUIDs are required, use `NEWSEQUENTIALID()` or a nonclustered PK with an identity clustered index.
- **Strings:** Use `VARCHAR(n)` / `NVARCHAR(n)` sized realistically; avoid `VARCHAR(MAX)` / `NVARCHAR(MAX)` on indexed or frequently sorted columns (blocks in-row storage and hurts memory grants).
- **Timestamps:** Use `DATETIME2(3)` or `DATETIMEOFFSET(3)` (UTC), never legacy `DATETIME`.
- **Exact Decimals:** Use `DECIMAL(p, s)`, never `FLOAT`/`REAL` or legacy `MONEY` (rounding quirks in division).

## Indexing & Query Plans
- **Covering Indexes:** Use `CREATE NONCLUSTERED INDEX IX_... ON dbo.Table (KeyCol1, KeyCol2) INCLUDE (PayloadCol1, PayloadCol2) WHERE IsActive = 1;` to eliminate Key Lookups.
- **Columnstore Indexes:** Use Clustered Columnstore Indexes (CCI) for large analytical/fact tables (>1M rows) and Nonclustered Columnstore for HTAP reporting.
- **Parameter Sniffing:** Watch for skewed distributions causing bad cached plans; evaluate Query Store plan forcing, `OPTION (RECOMPILE)` for infrequent reporting queries, or statistics updates before rewriting queries.
- **Verification:** Enable `SET STATISTICS IO, TIME ON;` and inspect Actual Execution Plans (logical reads, Key Lookups, implicit conversions `CONVERT_IMPLICIT` on mismatched `VARCHAR`/`NVARCHAR`, spills to `tempdb`).

## Locking, Isolation & Zero-Downtime Migrations
- **RCSI:** Enable `READ_COMMITTED_SNAPSHOT ON` (RCSI) for OLTP workloads so readers don't block writers and writers don't block readers.
- **Online DDL:** On Enterprise Edition / Azure SQL, use `WITH (ONLINE = ON, WAIT_AT_LOW_PRIORITY (MAX_DURATION = 1 MINUTES, ABORT_AFTER_WAIT = SELF))` for index builds and supported `ALTER` statements so schema-modification (`Sch-M`) locks never stall production traffic.
- **Batched DML:** Batch large deletes/updates (`DELETE TOP (5000) ...`) to prevent lock escalation to full table locks and transaction log (`LDF`) blowups.

## Operations & HA
- **Query Store:** Keep Query Store enabled on every production database for regression detection and plan history.
- **TempDB:** Pre-size equal-sized `tempdb` data files (up to 8 files matching vCPU count) to avoid PFS/GAM/SGAM contention.
- **HA & Backups:** Always On Availability Groups (AG) for HA/DR; ensure `FULL` recovery model databases have scheduled transaction log backups so the log truncates cleanly.
