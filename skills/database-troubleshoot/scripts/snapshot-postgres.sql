-- Read-only first look at PostgreSQL 13 or later. Works with a login that has only pg_monitor.
--   psql "service=<name>" -X -f snapshot-postgres.sql
-- Query text can hold client data, so it is cut short, and statements that set a password are hidden. Do not paste it into a client report.
\set ON_ERROR_STOP off
\pset pager off
\pset footer off
SET default_transaction_read_only = on;
SET statement_timeout = '8s';
SET lock_timeout = '1s';
SET application_name = 'jstack-snapshot';

\echo '== server'
SELECT now() AT TIME ZONE 'UTC' AS utc, current_setting('server_version') AS version, pg_is_in_recovery() AS is_replica,
       date_trunc('second', now() - pg_postmaster_start_time()) AS uptime, current_database() AS db, current_user AS login;

\echo '== connections (compare used with max)'
SELECT count(*) AS used, current_setting('max_connections')::int AS max,
       count(*) FILTER (WHERE state = 'active') AS active, count(*) FILTER (WHERE state = 'idle') AS idle,
       count(*) FILTER (WHERE state LIKE 'idle in transaction%') AS idle_in_tx,
       count(*) FILTER (WHERE wait_event_type = 'Lock') AS waiting_on_lock
FROM pg_stat_activity WHERE backend_type = 'client backend';

\echo '== what active sessions wait for (blank means running on CPU)'
SELECT coalesce(wait_event_type, '') AS type, coalesce(wait_event, '') AS event, count(*)
FROM pg_stat_activity WHERE state = 'active' AND backend_type = 'client backend' AND pid <> pg_backend_pid()
GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 8;

\echo '== who blocks whom (a blocker that is itself unblocked is the one to look at)'
SELECT w.pid AS waiting, b.pid AS blocker, b.usename AS blocker_user, b.application_name AS blocker_app, b.state AS blocker_state,
       cardinality(pg_blocking_pids(b.pid)) = 0 AS is_root, date_trunc('second', now() - b.xact_start) AS blocker_tx_age,
       CASE WHEN b.query ~* 'password' THEN '(hidden)' ELSE left(regexp_replace(b.query, '\s+', ' ', 'g'), 80) END AS blocker_last_query
FROM pg_stat_activity w CROSS JOIN LATERAL unnest(pg_blocking_pids(w.pid)) AS p(pid) JOIN pg_stat_activity b ON b.pid = p.pid
ORDER BY is_root DESC, b.xact_start LIMIT 15;

\echo '== oldest transactions (they hold locks and stop cleanup)'
SELECT pid, usename, application_name AS app, state, date_trunc('second', now() - xact_start) AS tx_age,
       date_trunc('second', now() - query_start) AS query_age, CASE WHEN query ~* 'password' THEN '(hidden)' ELSE left(regexp_replace(query, '\s+', ' ', 'g'), 80) END AS query
FROM pg_stat_activity WHERE xact_start IS NOT NULL AND pid <> pg_backend_pid() AND backend_type = 'client backend'
ORDER BY xact_start LIMIT 10;

\echo '== replication as seen from a primary'
SELECT application_name, client_addr, state, sync_state, replay_lag,
       pg_size_pretty(pg_wal_lsn_diff(CASE WHEN pg_is_in_recovery() THEN pg_last_wal_receive_lsn() ELSE pg_current_wal_lsn() END, replay_lsn)) AS behind
FROM pg_stat_replication;

\echo '== replication as seen from a replica (large only matters while the primary is writing)'
SELECT date_trunc('second', now() - pg_last_xact_replay_timestamp()) AS since_last_replay WHERE pg_is_in_recovery();

\echo '== replication slots (an inactive slot keeps WAL and can fill the disk)'
SELECT slot_name, active, wal_status,
       pg_size_pretty(pg_wal_lsn_diff(CASE WHEN pg_is_in_recovery() THEN pg_last_wal_receive_lsn() ELSE pg_current_wal_lsn() END, restart_lsn)) AS wal_kept
FROM pg_replication_slots;

\echo '== this database (cache hit below 95% on a busy OLTP system deserves a look)'
SELECT pg_size_pretty(pg_database_size(current_database())) AS size, numbackends, deadlocks, temp_files, pg_size_pretty(temp_bytes) AS temp,
       round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 1) AS cache_hit_pct, xact_rollback, stats_reset
FROM pg_stat_database WHERE datname = current_database();

\echo '== transaction ID age (emergency near 2 billion, autovacuum forces work at 200 million by default)'
SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database ORDER BY 2 DESC LIMIT 3;

\echo '== tables with the most dead rows'
SELECT schemaname || '.' || relname AS table, n_live_tup AS live, n_dead_tup AS dead, last_autovacuum, last_autoanalyze, seq_scan, idx_scan
FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 6;

\echo '== maintenance running now'
SELECT pid, relid::regclass AS table, phase, heap_blks_scanned, heap_blks_total FROM pg_stat_progress_vacuum;
SELECT pid, relid::regclass AS table, command, phase, blocks_done, blocks_total FROM pg_stat_progress_create_index;

\echo '== most expensive statements since the last reset (needs pg_stat_statements)'
SELECT count(*) > 0 AS has_pss FROM pg_extension WHERE extname = 'pg_stat_statements' \gset
\if :has_pss
SELECT queryid, calls, round(total_exec_time::numeric / 1000, 1) AS total_s, round(mean_exec_time::numeric, 1) AS mean_ms, rows,
       CASE WHEN query ~* 'password' THEN '(hidden)' ELSE left(regexp_replace(query, '\s+', ' ', 'g'), 90) END AS query
FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 8;
\else
\echo '(pg_stat_statements is not installed in this database)'
\endif
\echo '== end'
