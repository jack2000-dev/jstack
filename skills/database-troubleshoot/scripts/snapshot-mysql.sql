-- Read-only first look at MySQL 8.0.22 or later.
--   mysql --defaults-group-suffix=_<name> --table --force < snapshot-mysql.sql
-- MariaDB names some of these differently. Query text can hold client data, so it is cut short.
SET SESSION TRANSACTION READ ONLY;
SET SESSION max_execution_time = 8000;
SET SESSION lock_wait_timeout = 1;

SELECT '== server' AS '';
SELECT UTC_TIMESTAMP() AS utc, VERSION() AS version, @@hostname AS host, @@read_only AS read_only, @@super_read_only AS super_read_only, CURRENT_USER() AS login;

SELECT '== connections and activity (compare Threads_connected with max_connections)' AS '';
SELECT 'max_connections' AS name, @@max_connections AS value
UNION ALL SELECT VARIABLE_NAME, VARIABLE_VALUE FROM performance_schema.global_status
WHERE VARIABLE_NAME IN ('Uptime', 'Threads_connected', 'Threads_running', 'Max_used_connections', 'Aborted_connects', 'Connection_errors_max_connections',
  'Slow_queries', 'Innodb_row_lock_current_waits', 'Innodb_row_lock_time_avg', 'Innodb_buffer_pool_wait_free', 'Innodb_buffer_pool_reads',
  'Innodb_buffer_pool_read_requests', 'Created_tmp_disk_tables', 'Innodb_log_waits');

SELECT '== sessions that are doing something, oldest first' AS '';
SELECT ID, USER, DB, COMMAND, TIME AS seconds, STATE, LEFT(REPLACE(INFO, '\n', ' '), 80) AS query
FROM performance_schema.processlist
WHERE COMMAND NOT IN ('Sleep', 'Daemon') AND ID <> CONNECTION_ID() ORDER BY TIME DESC LIMIT 12;

SELECT '== row lock waits' AS '';
SELECT wait_age, locked_table, waiting_pid, blocking_pid, blocking_trx_age, LEFT(blocking_query, 80) AS blocking_query
FROM sys.innodb_lock_waits ORDER BY wait_age_secs DESC LIMIT 10;

SELECT '== metadata lock waits (often a schema change behind an open transaction)' AS '';
SELECT object_schema, object_name, waiting_pid, waiting_query_secs, blocking_pid FROM sys.schema_table_lock_waits WHERE waiting_pid <> blocking_pid LIMIT 10;

SELECT '== oldest transactions (a sleeping one still holds its locks)' AS '';
SELECT t.trx_mysql_thread_id AS pid, t.trx_state, TIMESTAMPDIFF(SECOND, t.trx_started, NOW()) AS seconds, t.trx_rows_locked, t.trx_rows_modified,
       p.COMMAND, LEFT(t.trx_query, 80) AS query
FROM information_schema.INNODB_TRX t LEFT JOIN performance_schema.processlist p ON p.ID = t.trx_mysql_thread_id
ORDER BY t.trx_started LIMIT 10;

SELECT '== undo history (steady growth means an old transaction is stopping cleanup)' AS '';
SELECT NAME, COUNT FROM information_schema.INNODB_METRICS WHERE NAME = 'trx_rseg_history_len';

SELECT '== replication, from this replica (empty on a primary)' AS '';
SHOW REPLICA STATUS;
SELECT CHANNEL_NAME, WORKER_ID, SERVICE_STATE, LAST_ERROR_NUMBER, LEFT(LAST_ERROR_MESSAGE, 120) AS last_error
FROM performance_schema.replication_applier_status_by_worker WHERE LAST_ERROR_NUMBER <> 0;

SELECT '== most expensive statements since start (literals already removed)' AS '';
SELECT SCHEMA_NAME, COUNT_STAR AS calls, ROUND(SUM_TIMER_WAIT / 1e12, 1) AS total_s, ROUND(AVG_TIMER_WAIT / 1e9, 1) AS mean_ms,
       SUM_ROWS_EXAMINED AS examined, SUM_ROWS_SENT AS sent, LEFT(DIGEST_TEXT, 90) AS query
FROM performance_schema.events_statements_summary_by_digest ORDER BY SUM_TIMER_WAIT DESC LIMIT 8;

SELECT '== largest tables on disk' AS '';
SELECT NAME, ROUND(FILE_SIZE / 1048576) AS mb FROM information_schema.INNODB_TABLESPACES ORDER BY FILE_SIZE DESC LIMIT 8;
SELECT '== end' AS '';
