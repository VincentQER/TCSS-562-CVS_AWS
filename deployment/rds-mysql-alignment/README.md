# Joe-aligned RDS MySQL preparation

## Status and boundaries

LOCAL PREPARATION ONLY, 2026-11-26. The project remains paused. No instance, database, user, Secret, IAM policy, security group, Lambda or parameter group was created/modified. No stopped resource was started. No SQL, Prepare, cloud data test or benchmark ran. Old Aurora, Secrets, packages and historical reports remain preserved. An explicit opt-in RDS code path is now implemented and built; old Aurora/local paths remain compatible. See [the implementation and operation packet](IMPLEMENTATION.md). No live cutover or real-RDS compatibility/performance success is claimed.

Joe has now agreed to the complete hardware target: 20 GiB gp3 with the included 3000 IOPS / 125 MiB/s baseline. Actual new-resource metadata remains unobserved because no instance has been created. See [the current gp3 review](GP3_STORAGE_REVIEW.md) for minimums, included performance, prices and the closed Joe storage confirmation. The prior gp2 preparation snapshot is preserved under the new read-only evidence directory.

The user-specified target is **RDS for MySQL Community 8.4.11, db.m7g.xlarge (4 vCPU/16 GiB, Graviton3), Single-AZ, 20 GiB gp3, us-east-2**. This is a separate RDS instance proposal, not an Aurora engine-version/class modification. No Aurora-to-RDS engine migration, snapshot restore or reuse of the old Aurora database is assumed.

## Completed read-only availability checks

Evidence: `test-output/rds-mysql-alignment-readonly-20261126T191755Z-7b583c24`. Exact account `803964124311` and identity `arn:aws:iam::803964124311:user/tlq-dev` were verified using explicit `tcss562-dev` / `us-east-2` before RDS reads.

- `DescribeDBEngineVersions` returned MySQL `8.4.11`, family `mysql8.4`.
- The latest gp3 orderability read (`test-output/rds-gp3-readonly-20261126T192512Z-a0a08eef`) returned mysql 8.4.11 / db.m7g.xlarge / gp3, capacity range 20-65536 GiB, AZs us-east-2a/b/c. The 20 GiB target is supported without increasing it. The earlier gp2 5-65536 GiB response remains preserved as historical evidence only.
- `MultiAZCapable: true` means optional Multi-AZ support, not a Multi-AZ requirement. The future instance request must explicitly select `MultiAZ=false`; Single-AZ is the proposed topology. Orderability does not reserve capacity or prove a new instance exists.
- `DescribeEngineDefaultParameters(mysql8.4)` was denied and recorded in `engine-default-read-gap.json`. No permission expansion/retry was attempted. Family metadata and published defaults are not evidence of Joe's effective parameter group or SQL session values.
- Joe's parameter group name/overrides, endpoint and effective SQL metadata were not provided; no connection to Joe's instance was attempted.

See [RDS instance-class support](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Concepts.DBInstanceClass.Support.html) and [MySQL parameter groups](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Appendix.MySQL.Parameters.html).

## Three parameter categories and confirmed storage

Joe confirmed **20 GiB gp3, included 3000 IOPS / 125 MiB/s, no extra performance**. This is no longer pending; later local instance metadata checks are deployment acceptance.

[CREATION_CHECKLIST.md](CREATION_CHECKLIST.md) organizes the concrete resources, costs, minimum permissions and administrator Lambda-permission steps, plus:

1. Business-result charset/collation/relevant SQL-mode/InnoDB/canonical contracts must be explicit before business DDL or validation.
2. Suitable engine defaults can be used and actual values recorded for time zones in the current string-date/aggregate-only workload, lowercase table names, serial-workload isolation and non-semantic memory/durability/operational settings. Defaults are not assumed identical; disclose material performance differences.
3. Each side independently manages passwords, credentials, endpoint/account/Secret/IAM/network identifiers and compatible CA/TLS/authentication. **Do not require or share identical passwords, credentials or certificates.**

`target.review.json: joePending` now holds only category-1 items; `defaultAndRecord` and `independentConnectionSettings` hold the other categories. The safe settings template still records our actual observations, but its business-agreement flag does not require equality of unrelated defaults or connection secrets. The existing SELECT/SHOW inspection SQL is available for later separately authorized metadata collection and has not been executed here.

## Prepared local artifacts

- `target.review.json`: confirmed target, proposed isolated identifiers, pending Joe settings and cutover gates. New instance name `tcss562-sync-rds-mysql` and schema `tcss562_sync_rds_v1` are proposals, not existing resources or Joe-supplied names.
- `00-create-database.REVIEW.sql`: unresolved charset/collation placeholders deliberately prevent blind execution. No schema creation is authorized.
- `payment_aggregates.canonical.sql`: byte-identical copy of the current authoritative SQL resource, including two DDLs and three queries.
- `tables.REVIEW.sql`: same two table definitions with only the proposed new database qualifier added; no DROP, deduplication or conversion change. InnoDB and approved database defaults must be verified first. The object tracker remains empty under this synchronous contract.
- `02-grants.REVIEW.sql`: minimal grants for proposed separate preparation/Load/Query accounts on the two new schema tables only. Accounts must first be provisioned under an approved secure workflow; this file contains no password or account-creation command.
- `lambda-config.review.json`: proposed per-function endpoint/schema/Secret adjustments, unresolved fields and required target guards. It is intentionally not directly applicable to the current unmodified runtime.
- `validation-plan.review.json`: future pre-Prepare guards, exact 1K correctness/timing counts, independent-reference requirements and platform provenance.
- `prepared-artifacts.json`: local preparation status and canonical SQL hash.

Local validation parsed all JSON, compared canonical bytes and checked the two qualified table statements. No SQL was executed and no database compatibility/performance success is claimed.

## Minimum accounts, TLS, Secrets and networking

Use a separate new application database and three separate runtime accounts. Preparation gets CREATE/DROP on **only** `payments_raw` and `loaded_destination_objects`; Load gets SELECT/INSERT on **only** `payments_raw`; Query gets SELECT on **only** `payments_raw`. No runtime account gets CREATE DATABASE/USER, GRANT OPTION, global privileges, ALTER, DELETE, UPDATE or administrator access. No uniqueness constraint is added for source records. The administrator provisions accounts with REQUIRE SSL and approved authentication; initial database/account setup is outside per-round Prepare. A local independent SQL reference, if used, needs session temporary-table privileges only in its isolated reference schema, not on cloud business tables.

Propose new dedicated RDS preparation/Load/Query Secrets rather than overwriting Aurora Secrets. Actual ARNs/passwords do not exist yet. An existing administrator must review the secure password-delivery/bootstrap mechanism before account creation: do not substitute plaintext passwords in SQL, environment variables, command arguments or logs, and do not use a password-generating command that prints returned passwords. The existing Secret JSON contract remains `username`/`password`; host/schema stay in reviewed non-secret configuration, no master Secret in runtime. Proposed account names are `tlq_prepare_rds`, `tlq_load_rds`, `tlq_query_rds`, requiring preparation-identity guard adaptation.

Keep Connector/J `VERIFY_IDENTITY`, the actual new RDS endpoint hostname, a reviewed public RDS CA truststore and TLS 1.2/1.3 compatibility. The old public-certificate truststore may be reusable only after checking the new instance's actual CA and validity; do not disable verification, use an IP address or enable public-key retrieval as an unreviewed workaround. Preserve no-autoReconnect/no-INSERT-retry settings and connection/statement warning handling. Existing Connector/J 8.4.0 has not been tested against the proposed new instance; do not call that compatibility verified. [RDS MySQL features/TLS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/MySQL.Concepts.FeatureSupport.html).

Propose private RDS in the application VPC, a DB subnet group spanning at least two AZs even though the DB instance is Single-AZ, and inbound TCP 3306 from only the application Lambda SG. Verify routing, NACL return paths, DNS and endpoint resolution; keep public access off. Reuse suitable existing VPC/subnets/Secrets endpoint only after read-only review. No proxy/NAT/new orchestration component is assumed. DB-connecting Lambda functions need suitable private subnet/SG settings and HTTPS access to Secrets Manager through the reviewed existing route/endpoint. New exact Secret ARNs will require administrator review of execution-role and existing endpoint-policy allowances; preserve old permissions needed for rollback, without wildcard expansion. KMS permissions depend on the explicitly selected key; do not assume a new customer-managed key or add broad decrypt permissions.

## Runtime and client implementation completed locally

The opt-in `rds-mysql-v1` profile is implemented in `RoundTarget`, connection/preparation target guards and the existing Load/Query adapters. Default `aurora-v2` and local behavior remain covered by regression tests. RDS configuration binds the proposed exact instance endpoint pattern, explicit expected host, new schema, role-specific new Secret namespace/account, port 3306 and VERIFY_IDENTITY. Effective RDS account/catalog/server version are checked before application SQL.

The locked Bash round entry accepts `--database-profile rds-mysql-v1 --rds-target-file FILE --rds-settings-file FILE`. Before any destructive Prepare HTTP request, `rds_profile.py` checks fresh exact identity, instance hardware/storage/state, all four deployed code hashes, DB handler environment bindings and IAM/BUFFERED URL mappings. An old/mixed Prepare, wrong gp2/capacity/performance, unknown settings or mismatched code stops before HTTP. JSON snapshots/readiness hashes are retained. The approved-settings template remains PENDING because hardware agreement does not establish database semantics.

`verify_timing_1k.py --require-rds` verifies snapshot provenance in addition to independent CSV/Decimal group checks and signed timing; it also recomputes Min/Max/Avg/sample counts. Historical Aurora runs cannot be relabelled as RDS. Larger-reference/100K wrappers retain their old dataset assumptions and are not RDS validation entries. Existing initializer and broad deployment helpers are still prohibited for the cutover.

Detailed files, local checks, package hashes, unresolved parameters and concrete future creation/permission/deployment/one-1K/rollback steps are in [IMPLEMENTATION.md](IMPLEMENTATION.md). Actual endpoint/Secret identifiers, database settings, IAM resolution and all live deployment/testing remain future gates.

## Unresolved Lambda permissions and administrator responsibilities

The prior sole Transform `UpdateFunctionCode` attempt on `arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-transform` was denied. Only generic `ACCESS_DENIED` survived; exact AWS reason/policy layer remains unknown. The three function code hashes/RevisionIds were subsequently confirmed unchanged. No retry or policy probe is included in this alignment preparation. See [paused diagnosis](../PAUSED_READONLY_DIAGNOSIS.md).

Prefer existing administrator authority with no broad developer grant. Separate future reviews must cover: new RDS instance/subnet/SG/parameter resources if needed; secure account/Secret setup; exact runtime Secret/endpoint permissions; guarded code updates for the approved functions; and the strictly reviewed DB environment/configuration changes. Never attach broad historical lifecycle policies to bypass the code denial. `UpdateFunctionConfiguration` is now a distinct needed action for DB endpoint/schema/Secret changes; code-only permission is insufficient for this cutover. PassRole is relevant only if the request assigns/changes a role, not a reason to grant it automatically. Preserve existing execution roles and URLs where suitable.

## Estimated cost and evidence

Public AWS Ohio On-Demand RDS MySQL Single-AZ catalog, publication `2026-11-26T15:30:47Z` (version `20261126153047`), effective rate date `2026-11-01`:

| Item | Rate / example |
| --- | --- |
| db.m7g.xlarge, 4 vCPU/16 GiB Graviton3 | $0.337 per instance-hour |
| 20 GiB gp3 allocated storage | $0.115 per GB-month x 20 = approximately $2.30/month; includes 3000 IOPS / 125 MiB/s |
| Additional performance at eligible capacity tiers only | $0.02 per additional IOPS-month; $0.08 per additional MiB/s-month. Not applicable to extra provisioning at the requested 20 GiB |
| Illustrative continuously running 730-hour month | $246.01 compute + $2.30 storage = approximately **$248.31/month** |
| A shorter experiment | Compute is $0.337 × billable instance-hours; storage charged for its actual retained allocation/time |

Source: [AWS regional AmazonRDS public price catalog](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-2/index.json). Current gp3 extracted evidence is `test-output/rds-gp3-readonly-20261126T192512Z-a0a08eef/price-evidence.json`; the prior `rds-mysql-price-products.json` retains the old gp2 extraction. Compute SKU `U6NDX53KM7UDDVJ8`, rate code `U6NDX53KM7UDDVJ8.JRTCKXETXF.6YS6EN2CT7`; gp3 storage SKU `STH8UQ6E4YZETGRC`, rate code `STH8UQ6E4YZETGRC.JRTCKXETXF.6YS6EN2CT7`. Exclude the separate UnusedBox capacity-reservation product. The public catalog SHA-256 is `eb4dc63e4c13621f6517ba1751eb37a1820a9db0b65b19606dece3e6017434b2` and remains preserved in the earlier same-day diagnostic archive.

This excludes excess backups/snapshots, transfer, logs/monitoring, Secrets, endpoints, Lambda/client costs, taxes, discounts/credits and all retained Aurora costs. It is not a quoted total or a requirement to run for 730 hours. Keeping old Aurora preserves rollback/evidence but can incur additional running compute and retained storage/backup/Secret costs; this task does not stop it. Joe's retention/monitoring/autoscaling settings remain unknown. Preserve the latest gp3 target at 20 GiB; do not increase capacity to access a higher baseline or additional performance settings. At 20-399 GiB RDS MySQL gp3 includes 3,000 IOPS / 125 MiB/s; this is storage configuration, not a measured application-throughput guarantee. Joe's 20 GiB/3000 IOPS/125 MiB/s choice is confirmed; subsequent local metadata/pending-change checks are deployment acceptance, not another teammate question. Cache/workload and effective instance I/O limits still matter for comparison. [RDS MySQL pricing](https://aws.amazon.com/rds/mysql/pricing/) and [RDS storage](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_Storage.html).

## Future implementation and independent verification sequence

Every cloud stage below needs separate applicable explicit authorization; none was executed:

1. Obtain Joe's safe SQL/parameter metadata and complete the comparison matrix. Resolve differing semantics, secure transport and target resource identifiers before replacing review placeholders. The exact version/class/Single-AZ/20 GiB gp3/3000 IOPS/125 MiB/s target is already agreed; record remaining experiment conditions without reopening storage confirmation.
2. Administrator creates a **separate** private encrypted RDS instance under the approved configuration, with explicit minor-upgrade/maintenance/retention/autoscaling choices; no recreation, in-place conversion or deletion of old Aurora. Confirm current availability/orderability again before creation; never start a stopped resource without authorization.
3. Verify instance metadata and effective SQL/session/TLS settings, then securely provision the new schema/accounts/Secrets. Use reviewed canonical DDL/grants; no source uniqueness or business-field/amount-rule changes. No administrator password enters a Lambda request, runtime environment or report.
4. Review the locally implemented RDS runtime/client guards and successful offline doubles/negative isolation tests. Use the new versioned artifact and provenance in IMPLEMENTATION.md; rebuild/review if the approved target naming or source changes. Current archived Aurora timing JAR is not relabelled as RDS-ready.
5. Resolve the code-update permission issue administratively without probing by repeated updates. Stop all clients. Capture safe old code/configuration/RevisionId and new target metadata. Apply only the separately approved function code/configuration changes, including Prepare's required target changes, single attempt and guarded by fresh RevisionIds. Preserve old roles/Secret access needed for rollback. Do not invoke Prepare as a deployment check.
6. Recheck all four relevant handler profiles and new RDS metadata before any data request. Reconcile any existing round lock instead of deleting it. Only after separately resumed authorization, run exactly one new 1K round: one Prepare, 200/200/200/200/198 serial Transform/Load batches, then overall/state/hospital queries, no Load or uncertain-commit retry. Any failure stops and retains lock/raw reports.
7. Independently recompute the exact source CSV using Decimal and compare every saved group/count/sum: 998 rows, total 14493.04, group counts 1/36/1. Confirm all fields/duplicates using a separately approved read-only observer where required. The known 1K oracle is a reference for this exact source, not evidence of arbitrary MySQL collation equivalence. Larger datasets require an independent MySQL 8.4.11 SQL/collation reference under the actual agreed settings.
8. Require five Transform, five Load, three Query processing samples and five handoffs. Check round/batch/T1/T2 correlation, missing fields, signed negative samples, and recompute Min/Max/Avg/sample counts from raw timing. Preserve Prepare separately and preparation-through-final-Query boundaries; reference computation stays outside those timings. Custom handler epoch-ms/monotonic timing is not SAAF; cross-environment clock skew remains unmeasured.
9. Save platform provenance (`RDS_MYSQL_COMMUNITY`, exact engine/class/storage/topology/parameter evidence and new endpoint/Secret metadata hashes), source/package/client hashes and complete independent verification with the new run. Mark old Aurora durations as **historical Aurora functional observations only**. Never use them as new RDS performance measurements or claim matching hardware/semantics before confirmation. No automatic 10K/100K or repeated benchmark follows 1K.

## Rollback and retained evidence

There is no cloud rollback to execute now because no cutover occurred. For a later authorized rollback, first stop clients and reconcile any submitted operation/uncertain commit; never restart a round or remove a lock automatically. Restore the **matching old code plus old DB endpoint/schema/Secret configuration** for Prepare/Load/Query using safe captured metadata and fresh RevisionIds, and Transform's matching code if it was updated. Code-only rollback is insufficient once DB configuration has changed. Recheck the restored profile without invoking Prepare; a test/reset of old Aurora needs separate authorization and must not overwrite preserved data.

Preserve old Aurora, old Secrets, exact validated v2 rollback ZIPs, old/new configuration evidence, public CA truststores, timing packages and all original passing/failed reports. Preserve new RDS/Secrets and failed-run reports too; do not delete them as automatic cleanup or undo data by destructive SQL. If old Aurora is stopped, report that state and wait for explicit start authorization. Instance/database removal or cost-control changes remain separate decisions.

## Remaining gates and search record

Completed: target availability, public price extraction, source/guard impact review, review profiles/DDL/minimum grants/inspection SQL/validation plan and local structural checks. Pending: explicit business-result semantics, locally recorded defaults and independently secure endpoint/network/CA/Secret/account setup, administrator permission resolution, all resource creation/deployment and all live correctness/performance verification. Confirmed gp3 capacity/performance is not a pending teammate item. Runtime/client implementation, offline tests and a new package are now completed; see IMPLEMENTATION.md.

The previously read smart-search workflow was used; OpenCLI was unavailable in its registry preflight, so only AWS official documentation/public catalog was used. This task used one public search for RDS MySQL/m7g/gp2/parameters/TLS plus direct official-page reads and the preserved same-day Ohio catalog. No AI-generated search source or third-party price table was relied on.
