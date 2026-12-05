-- READ ONLY. Run separately on Joe and the NEW RDS instance after authorization.
-- Use hidden password entry and VERIFY_IDENTITY TLS; do not echo connection secrets.
-- This file performs no DDL/DML, Prepare, session mutation, or payment-data SELECT.
SELECT VERSION() AS engine_version, @@version_comment AS engine_comment,
       DATABASE() AS selected_database, CURRENT_USER() AS effective_account;
SELECT @@GLOBAL.character_set_server AS character_set_server,
       @@GLOBAL.collation_server AS collation_server,
       @@GLOBAL.sql_mode AS global_sql_mode, @@SESSION.sql_mode AS session_sql_mode,
       @@GLOBAL.time_zone AS global_time_zone, @@SESSION.time_zone AS session_time_zone,
       @@system_time_zone AS system_time_zone,
       @@lower_case_table_names AS lower_case_table_names,
       @@default_storage_engine AS default_storage_engine;
SELECT @@SESSION.character_set_client AS character_set_client,
       @@SESSION.character_set_connection AS character_set_connection,
       @@SESSION.character_set_results AS character_set_results,
       @@SESSION.collation_connection AS collation_connection,
       @@SESSION.transaction_isolation AS transaction_isolation;
SHOW GLOBAL VARIABLES WHERE Variable_name IN (
  'innodb_dedicated_server', 'innodb_buffer_pool_size', 'innodb_redo_log_capacity',
  'innodb_flush_log_at_trx_commit', 'sync_binlog', 'max_connections',
  'max_allowed_packet', 'require_secure_transport', 'tls_version',
  'binlog_format', 'log_bin', 'authentication_policy');
SHOW SESSION STATUS WHERE Variable_name IN ('Ssl_cipher', 'Ssl_version');
-- Inspect both the Console-created database and the guarded application schema.
-- AWS DBName metadata alone is not proof of SQL existence or permissions.
SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME
FROM information_schema.SCHEMATA
WHERE SCHEMA_NAME IN ('tlq', 'tcss562_sync_rds_v1') OR SCHEMA_NAME = DATABASE();
SELECT TABLE_NAME, ENGINE, TABLE_COLLATION
FROM information_schema.TABLES
WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ('payments_raw', 'loaded_destination_objects');
SELECT TABLE_NAME, ORDINAL_POSITION, COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE,
       COLUMN_DEFAULT, CHARACTER_SET_NAME, COLLATION_NAME, EXTRA
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ('payments_raw', 'loaded_destination_objects')
ORDER BY TABLE_NAME, ORDINAL_POSITION;
SELECT TABLE_NAME, INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME, SUB_PART
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME IN ('payments_raw', 'loaded_destination_objects')
ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX;
SHOW GRANTS FOR CURRENT_USER;
-- Authentication plugin and parameter-group overrides require the administrator's
-- allowlisted metadata. Never export mysql.user authentication_string or Secret values.
