-- Read-only first look at PostgreSQL 13 or later, as one query with one result.
-- For pgAdmin, DBeaver, DataGrip, or a cloud console, where the psql version does not run.
-- Paste all of it and run it. Query text can hold client data, so check it before you share it.
WITH activity AS (
  SELECT *, CASE WHEN query ~* 'password' THEN '(hidden)' ELSE left(regexp_replace(query, '\s+', ' ', 'g'), 100) END AS q
  FROM pg_stat_activity WHERE backend_type = 'client backend' AND pid <> pg_backend_pid()
), wal AS (
  SELECT CASE WHEN pg_is_in_recovery() THEN pg_last_wal_receive_lsn() ELSE pg_current_wal_lsn() END AS now_lsn
), report (ord, rank, section, detail) AS (
  SELECT 1, 0::numeric, 'server', format('utc=%s version=%s replica=%s up=%s db=%s login=%s', to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM-DD HH24:MI:SS'),
         current_setting('server_version'), pg_is_in_recovery(), date_trunc('second', now() - pg_postmaster_start_time()), current_database(), current_user)
  UNION ALL
  SELECT 2, 0, 'connections', format('used=%s max=%s active=%s idle=%s idle_in_transaction=%s waiting_on_lock=%s', count(*), current_setting('max_connections'),
         count(*) FILTER (WHERE state = 'active'), count(*) FILTER (WHERE state = 'idle'),
         count(*) FILTER (WHERE state LIKE 'idle in transaction%'), count(*) FILTER (WHERE wait_event_type = 'Lock'))
  FROM activity
  UNION ALL
  SELECT 3, count(*), 'active sessions wait on', format('%s: %s', coalesce(wait_event_type || '/' || wait_event, 'nothing, running on CPU'), count(*))
  FROM activity WHERE state = 'active' GROUP BY wait_event_type, wait_event
  UNION ALL
  SELECT 4, count(*) + CASE WHEN cardinality(pg_blocking_pids(b.pid)) = 0 THEN 100000 ELSE 0 END, 'blocker',
         format('pid=%s root=%s blocks=%s user=%s app=%s state=%s transaction_age=%s last_query=%s', b.pid, cardinality(pg_blocking_pids(b.pid)) = 0, count(*),
                b.usename, b.application_name, b.state, date_trunc('second', now() - b.xact_start), b.q)
  FROM activity w CROSS JOIN LATERAL unnest(pg_blocking_pids(w.pid)) AS p(pid) JOIN activity b ON b.pid = p.pid
  GROUP BY b.pid, b.usename, b.application_name, b.state, b.xact_start, b.q
  UNION ALL
  (SELECT 5, extract(epoch FROM now() - xact_start), 'oldest transaction', format('pid=%s user=%s app=%s state=%s transaction_age=%s query_age=%s query=%s',
          pid, usename, application_name, state, date_trunc('second', now() - xact_start), date_trunc('second', now() - query_start), q)
   FROM activity WHERE xact_start IS NOT NULL ORDER BY xact_start LIMIT 6)
  UNION ALL
  SELECT 6, pg_wal_lsn_diff(now_lsn, replay_lsn), 'replica', format('name=%s state=%s sync=%s delay=%s behind=%s', application_name, state, sync_state, replay_lag,
         pg_size_pretty(pg_wal_lsn_diff(now_lsn, replay_lsn)))
  FROM pg_stat_replication, wal
  UNION ALL
  SELECT 7, pg_wal_lsn_diff(now_lsn, restart_lsn), 'replication slot', format('name=%s active=%s log_kept=%s', slot_name, active, pg_size_pretty(pg_wal_lsn_diff(now_lsn, restart_lsn)))
  FROM pg_replication_slots, wal
  UNION ALL
  SELECT 8, 0, 'this database', format('size=%s cache_hit=%s%% deadlocks=%s temp_written=%s rollbacks=%s', pg_size_pretty(pg_database_size(datname)),
         round(100.0 * blks_hit / nullif(blks_hit + blks_read, 0), 1), deadlocks, pg_size_pretty(temp_bytes), xact_rollback)
  FROM pg_stat_database WHERE datname = current_database()
  UNION ALL
  SELECT 9, 0, 'transaction ID age', format('oldest=%s (emergency near 2 billion)', max(age(datfrozenxid))) FROM pg_database
  UNION ALL
  (SELECT 10, n_dead_tup, 'dead rows', format('table=%s.%s live=%s dead=%s last_autovacuum=%s', schemaname, relname, n_live_tup, n_dead_tup, last_autovacuum)
   FROM pg_stat_user_tables WHERE n_dead_tup > 0 ORDER BY n_dead_tup DESC LIMIT 5)
)
SELECT section, detail FROM report ORDER BY ord, rank DESC NULLS LAST;
