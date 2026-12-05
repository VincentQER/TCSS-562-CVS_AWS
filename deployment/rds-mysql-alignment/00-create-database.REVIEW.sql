-- REVIEW ONLY. Not executable until Joe confirms both placeholders.
-- Proposed isolated schema on a NEW RDS instance, never on old Aurora.
CREATE DATABASE `tcss562_sync_rds_v1`
  CHARACTER SET {{JOE_CONFIRMED_CHARACTER_SET}}
  COLLATE {{JOE_CONFIRMED_COLLATION}};
