> Workflow update: administrator-owned initialization is now authoritative. Use [the current deployment runbook](aurora/README.md). Earlier developer infrastructure/Init permissions and Secret-tag prerequisites below are historical and must not be applied.

# First Aurora Deployment Review Plan (Not Executed)

## Boundaries

Read HANDOFF, PROGRESS, and AURORA_DEPLOYMENT; do not repeat already-passed local MySQL/full TLQ tests for status updates.
Confirmed Aurora MySQL/db.t4g.large/us-east-2/independent clusters, single writer/no reader/Standard. Current selection is 8.4.mysql_aurora.8.4.10; teammate engine alignment is pending, with no template default.
Read-only inventory passed; no database, full network/cloud Load/Query validation, or deployment authorization.
This is file preparation only: no resources/IAM changes, commit, or push.

## Proposed resources (names for approval)

| Resource | Proposed name/count | Notes |
| --- | --- | --- |
| Cluster | tcss562-sync-aurora, 1 | Independent, encrypted, Standard; teammate version alignment pending |
| Writer | tcss562-sync-writer, 1 | db.t4g.large, no reader, PubliclyAccessible=false |
| DB subnet group | tcss562-sync-db-subnets, 1 | Same VPC, at least two AZs |
| DB SG | 1 project group | 3306 from project Lambda SG only; Init shares it |
| App SG | tcss562-sync-app-sg, 1 | No inbound rules, restricted outbound |
| Secrets interface endpoint/SG | 1 each | Private DNS, 443 from app/initialization group, billed per AZ |
| Secrets | Admin/Load/Query, 1 each | Separate accounts; RDS-managed admin secret billed |
| Load/Query Lambda | 1 each | Java 21, AWS_IAM/BUFFERED; memory/time/concurrency reviewed separately |
| Execution roles/log groups | 2 each | Separate app roles, proposed log retention 7 days |
| Temporary Init/function role/log | 1 each | Shared App SG; remove function and temporary master-secret grant after initialization |

Reuse vpc-064db30f86f55ef36; candidates: 2a subnet-0e2f2a32aa80c0f5f, 2b subnet-0bc4a5d74fc15d7c9, 2c subnet-044ed71eff5575d0b. Choose two after route/DNS/ACL review. Do not modify default SG.
No S3/reader/Proxy/NAT/custom KMS key/EC2 bastion/public database. Keep existing us-west-2 Transform; migration requires a separate decision.

## Network and initialization

1. Authorized administrator/reviewed read-only identity checks routes/ACL/DNS/subnet groups/IPs/connectivity; existing five Describe permissions are insufficient.
2. App Lambda→writer:3306 and Secrets private endpoint:443. Private DNS and VERIFY_IDENTITY with trusted RDS CA; public-IP allocation does not give Lambda internet access or expose RDS.
3. Without NAT, provide the private Secret access path. It is not a JDBC endpoint. Alternative networking needs resource/cost review.
4. Temporary Init Lambda has no URL, direct authorized InvokeFunction, in-memory secrets only; no password event, SQL parameter/secret/raw-error logging.
5. Review separate Aurora SQL, never execute mysql-local/01-schema.sql against Aurora. Target only tcss562_sync.payments_raw, 75 raw strings, textual run_id, generated primary key/run_id index, InnoDB; no Record_ID uniqueness or rollback fixture.
6. Agree on DDL/lengths/utf8mb4 collation. Stop on existing objects; no DROP/overwrite/rebuild/IF NOT EXISTS masking differences. DDL may implicitly commit; failure is not a whole-transaction rollback claim. Review completed steps before recovery.
7. Separate Load SELECT/INSERT and Query SELECT accounts, REQUIRE SSL; no DDL/DELETE/UPDATE/global/GRANT OPTION. Preserve shared queries and current provisional amount behavior.
8. Verify schema/grants, revoke Init's master-secret access, remove Init. Shared App SG still permits project functions only. No master secret for app roles; failures pause without automatic initialization retry.

## Permission separation (not applied)

- Developer: only required project RDS/stack/SG/endpoint/function/log/secret actions, Ohio/ARN/name/tag constraints where supported. Creation, modification, and cleanup permissions are explicit; not every action supports resource-level scoping.
- Administrator creates reviewed roles. Developer PassRole only to fixed Load/Query/Init roles for lambda.amazonaws.com, not arbitrary role creation or attachment. Administrator checks required service-linked roles.
- Runtime roles: designated logs, necessary ENI management (some Resource=*); SourceFunctionArn Deny prevents direct function-code ENI management.
- Load/Query read only their own secret. Endpoint policy is an additional filter, not an IAM grant. Default service encryption keys; custom keys need separate Decrypt/key-policy/cost review.
- Init needs temporarily exact admin-secret read plus designated app secrets, logs, ENIs. SQL authority comes from the admin database account, not rds:*.
- Client: project IAM URLs only, with InvokeFunctionUrl/InvokeFunction URL conditions, no secret/admin data access. Password JDBC needs neither RDS control-plane creation nor rds-db:connect.
- Cleanup is project-scoped and cannot touch other users/default network/existing Transform/teammate resources. See [tightened policy review](aurora/POLICY_REVIEW.md) for tag limitations, fail-closed secret creation, ModifyDBCluster breadth, and administrator-only residual cleanup.

## Credentials and implementation prerequisites

RDS manages the admin password; separate random app passwords in Secrets Manager. Never put them in arguments/events/environment/repo/logs. Admin and app rotation are separate; app automatic rotation is not implemented.
MysqlConnectionFactory supports SDK default chain, ARN/region, TTL/invalidation/redaction shared by Load/Query; local doubles passed. Cloud environment holds only ARN/host/database/table metadata. See [configuration](SECRETS_CONFIGURATION.md).
Real Secrets/roles/private endpoint/RDS CA remain unverified. Local Init/candidate SQL are prepared, not Aurora-tested. See [commands](aurora/README.md).

## Costs

2026-11-09 Ohio prices, USD on-demand, recheck before deployment:

| Item | Rate/example |
| --- | --- |
| db.t4g.large | $0.146/hour; $106.58 for 730 hours |
| Standard storage | $0.10/GB-month; $1.00 for average 10 GB |
| Standard I/O | $0.20/million; 1 million $0.20 |
| Database example subtotal | $107.78/month, not entire design |
| Surplus CPU credits | $0.09/vCPU-hour, dependent on credits/load |
| Secrets | $0.40/secret-month + $0.05/10,000 API calls; 3 secrets $1.20 plus requests |
| Also include | Endpoint AZ-hours/bytes, Lambda, logs, backups/snapshots, transfer/cross-AZ, taxes |

Do not invent an exact total without usage assumptions. Endpoint standing costs matter; no NAT/Proxy. Independent clusters each incur their own compute/storage/I/O.
Sources: [RDS Ohio](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-2/index.json), [Aurora](https://aws.amazon.com/rds/aurora/pricing/), [Secrets](https://aws.amazon.com/secrets-manager/pricing/), [PrivateLink](https://aws.amazon.com/privatelink/pricing/). No new account/price queries in this document update. See the later explicit [cost scenario](aurora/CONFIGURATION_REVIEW.md).

## Execution and cleanup order

Before execution: teammate alignment→network/SQL review→local tools→exact policies/parameters/budget→explicit user approval. Verify exact tlq-dev identity and explicit profile/Ohio; stop on AccessDenied, never default/root fallback.
Stages: network/secrets→cluster/writer→schema/users→remove admin initialization access→app functions/URLs→new-run Aurora/cloud tests. Revalidate new environments/changes, not old passing tests for progress alone.

Cleanup requires approval, resource ownership review, and preservation of experiment metrics:
1. Stop client/in-flight Load/entry points; never replay uncertain batches.
2. Remove temporary Init and Load/Query functions/URLs, wait for ENIs; retain existing Transform unless separately authorized.
3. Decide final snapshots/backups/retention; approved deletion-protection change, writer removal, then cluster. Snapshots keep billing.
4. Remove unused project subnet group/endpoint/SGs. Administrator removes roles/inline grants; never VPC/subnets/default SG/teammate resources.
5. Administrator schedules project-created secrets with a recovery window; check RDS-managed secret lifecycle rather than treating it like app secrets.
6. Explicitly review retained logs/final snapshots/ENIs/endpoints/secrets and ongoing charges. Administrator separately reviews policy removal.
Stopping a database is not permanent cleanup. See [residual cleanup ownership](aurora/POLICY_REVIEW.md).
