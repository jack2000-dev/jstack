-- Read-only first look at SQL Server 2017 or later and Azure SQL Managed Instance.
--   sqlcmd -S <server> -d <database> -G -K ReadOnly -y 90 -i snapshot-sqlserver.sql
-- Needs VIEW SERVER STATE, or VIEW SERVER PERFORMANCE STATE from 2022 on.
-- Query text can hold client data, so it is cut short.
SET NOCOUNT ON;
SET LOCK_TIMEOUT 1000;
SET TRANSACTION ISOLATION LEVEL READ UNCOMMITTED;

PRINT '== server';
SELECT SYSUTCDATETIME() AS utc, CAST(SERVERPROPERTY('ServerName') AS varchar(60)) AS server, CAST(SERVERPROPERTY('ProductVersion') AS varchar(20)) AS version,
       CAST(SERVERPROPERTY('Edition') AS varchar(40)) AS edition, sqlserver_start_time, cpu_count, committed_kb / 1024 AS committed_mb, committed_target_kb / 1024 AS target_mb
FROM sys.dm_os_sys_info;

PRINT '== sessions';
SELECT COUNT(*) AS user_sessions, SUM(CASE WHEN status = 'running' THEN 1 ELSE 0 END) AS running, SUM(CASE WHEN open_transaction_count > 0 THEN 1 ELSE 0 END) AS with_open_tx,
       SUM(CASE WHEN open_transaction_count > 0 AND status = 'sleeping' THEN 1 ELSE 0 END) AS sleeping_with_open_tx
FROM sys.dm_exec_sessions WHERE is_user_process = 1;

PRINT '== active requests, longest first (blocker 0 means not blocked)';
SELECT TOP (12) r.session_id AS sid, r.blocking_session_id AS blocker, r.status, r.total_elapsed_time / 1000 AS seconds, r.cpu_time AS cpu_ms, r.logical_reads,
       r.wait_type, r.wait_time AS wait_ms, DB_NAME(r.database_id) AS db, CAST(s.program_name AS varchar(30)) AS program,
       CAST(REPLACE(REPLACE(SUBSTRING(t.text, r.statement_start_offset / 2 + 1, 80), CHAR(13), ' '), CHAR(10), ' ') AS varchar(80)) AS query
FROM sys.dm_exec_requests r JOIN sys.dm_exec_sessions s ON s.session_id = r.session_id OUTER APPLY sys.dm_exec_sql_text(r.sql_handle) t
WHERE s.is_user_process = 1 AND r.session_id <> @@SPID ORDER BY r.total_elapsed_time DESC;

PRINT '== root blockers (blocking others and not blocked themselves, often a sleeping session with an open transaction)';
SELECT s.session_id AS sid, s.status, s.open_transaction_count AS open_tx, DATEDIFF(SECOND, s.last_request_end_time, GETDATE()) AS idle_s,
       CAST(s.host_name AS varchar(30)) AS host, CAST(s.program_name AS varchar(30)) AS program,
       (SELECT COUNT(*) FROM sys.dm_exec_requests x WHERE x.blocking_session_id = s.session_id) AS directly_blocked,
       CAST(REPLACE(REPLACE(LEFT(t.text, 80), CHAR(13), ' '), CHAR(10), ' ') AS varchar(80)) AS last_query
FROM sys.dm_exec_sessions s LEFT JOIN sys.dm_exec_connections c ON c.session_id = s.session_id OUTER APPLY sys.dm_exec_sql_text(c.most_recent_sql_handle) t
WHERE EXISTS (SELECT 1 FROM sys.dm_exec_requests x WHERE x.blocking_session_id = s.session_id)
  AND NOT EXISTS (SELECT 1 FROM sys.dm_exec_requests y WHERE y.session_id = s.session_id AND y.blocking_session_id <> 0);

PRINT '== waits right now';
SELECT TOP (8) wait_type, COUNT(*) AS tasks, MAX(wait_duration_ms) AS longest_ms
FROM sys.dm_os_waiting_tasks WHERE session_id IN (SELECT session_id FROM sys.dm_exec_sessions WHERE is_user_process = 1) AND session_id <> @@SPID
GROUP BY wait_type ORDER BY COUNT(*) DESC;

PRINT '== CPU queue (runnable tasks that stay above zero mean the CPU is the limit)';
SELECT SUM(runnable_tasks_count) AS runnable, SUM(current_tasks_count) AS tasks, COUNT(*) AS schedulers FROM sys.dm_os_schedulers WHERE status = 'VISIBLE ONLINE';

PRINT '== memory grants waiting';
SELECT COUNT(*) AS waiting, SUM(requested_memory_kb) / 1024 AS requested_mb FROM sys.dm_exec_query_memory_grants WHERE grant_time IS NULL;

PRINT '== transaction log use, and what stops it from being reused';
SELECT TOP (10) d.name, d.recovery_model_desc AS recovery, d.log_reuse_wait_desc AS reuse_wait, d.state_desc AS state,
       MAX(CASE WHEN p.counter_name LIKE 'Percent Log Used%' THEN p.cntr_value END) AS log_used_pct
FROM sys.databases d LEFT JOIN sys.dm_os_performance_counters p ON p.instance_name = d.name AND p.object_name LIKE '%:Databases%'
GROUP BY d.name, d.recovery_model_desc, d.log_reuse_wait_desc, d.state_desc ORDER BY log_used_pct DESC;

PRINT '== file latency since start (averages hide short spikes, and file 2 is usually the log)';
SELECT TOP (8) DB_NAME(database_id) AS db, file_id, io_stall_read_ms / NULLIF(num_of_reads, 0) AS read_ms, io_stall_write_ms / NULLIF(num_of_writes, 0) AS write_ms,
       size_on_disk_bytes / 1048576 AS size_mb
FROM sys.dm_io_virtual_file_stats(NULL, NULL) ORDER BY io_stall_read_ms + io_stall_write_ms DESC;

PRINT '== tempdb';
SELECT SUM(user_object_reserved_page_count) / 128 AS user_mb, SUM(internal_object_reserved_page_count) / 128 AS sort_and_hash_mb,
       SUM(version_store_reserved_page_count) / 128 AS version_store_mb, SUM(unallocated_extent_page_count) / 128 AS free_mb
FROM tempdb.sys.dm_db_file_space_usage;

PRINT '== availability groups (empty when not used)';
SELECT DB_NAME(database_id) AS db, is_primary_replica AS is_primary, synchronization_state_desc AS sync, synchronization_health_desc AS health,
       log_send_queue_size AS send_kb, redo_queue_size AS redo_kb, is_suspended
FROM sys.dm_hadr_database_replica_states;

PRINT '== most expensive cached statements';
SELECT TOP (8) q.execution_count AS calls, q.total_worker_time / 1000 AS cpu_ms, q.total_elapsed_time / 1000 / q.execution_count AS mean_ms, q.total_logical_reads / q.execution_count AS mean_reads,
       q.last_execution_time, CAST(REPLACE(REPLACE(SUBSTRING(t.text, q.statement_start_offset / 2 + 1, 80), CHAR(13), ' '), CHAR(10), ' ') AS varchar(80)) AS query
FROM sys.dm_exec_query_stats q CROSS APPLY sys.dm_exec_sql_text(q.sql_handle) t ORDER BY q.total_worker_time DESC;
PRINT '== end';
