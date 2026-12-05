-- REVIEW ONLY. New instance and proposed schema; never execute on old Aurora.
-- Accounts must already have been created using an approved hidden/generated-secret
-- workflow and REQUIRE SSL. No password, auth string, or Secret value belongs here.
-- Restrict network ingress to the application SG. Account host matching is reviewed
-- separately; '%' is a proposed VPC-only account host, not a public-access grant.
GRANT CREATE, DROP ON `tcss562_sync_rds_v1`.`payments_raw` TO 'tlq_prepare_rds'@'%';
GRANT CREATE, DROP ON `tcss562_sync_rds_v1`.`loaded_destination_objects` TO 'tlq_prepare_rds'@'%';
GRANT SELECT, INSERT ON `tcss562_sync_rds_v1`.`payments_raw` TO 'tlq_load_rds'@'%';
GRANT SELECT ON `tcss562_sync_rds_v1`.`payments_raw` TO 'tlq_query_rds'@'%';
-- No GLOBAL privilege, SUPER, GRANT OPTION, CREATE USER, CREATE DATABASE,
-- DELETE, UPDATE, ALTER or master-secret access is assigned to these runtime accounts.
-- Load's SELECT remains needed for its metadata/engine validation and prior contract.
