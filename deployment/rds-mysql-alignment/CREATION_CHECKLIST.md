# RDS creation, parameter decisions and administrator permissions

## Joe JDBC template recorded - 2026-11-26

User-provided template (declared configuration, not observed runtime evidence):

```text
jdbc:mysql://%s:%d/%s?useSSL=true&requireSSL=true&serverTimezone=UTC&rewriteBatchedStatements=true
```

Explicit template properties: `useSSL=true`, `requireSSL=true`, `serverTimezone=UTC`, `rewriteBatchedStatements=true`. Host, port and database remain formatting placeholders. No Connector/J version or effective runtime metadata was supplied. The UTC property does not establish actual server/global/session time-zone values; the batch rewrite option does not prove a particular execution shape or measured performance.

Connection/server/database/table/column charset and collation, and global/actual JDBC-session SQL mode remain unverified and pending. No approval flag or observed setting is filled from this template. The template alone does not establish certificate-chain or hostname verification. Our existing VERIFY_IDENTITY, independently validated CA trust and hostname verification remain required; do not replace them with these legacy flags merely to copy Joe's URL. No shared passwords, credentials or certificates are required.

Documentation only: no source/configuration runtime change, rebuild, AWS call, IAM change, connection, SQL, Prepare, deployment or test. Existing packages remain unchanged; Lambda permission denial and rollout pause remain unresolved.

## Current decision and scope

2026-11-26, documentation/planning update only. No AWS/public pricing query, resource change, IAM application, deployment, SQL, Prepare, build or test was executed. The existing built code/packages remain unchanged and the cloud rollout remains paused.

**CONFIRMED BY JOE, CLOSED:** RDS MySQL Community 8.4.11, db.m7g.xlarge (4 vCPU / 16 GiB), Single-AZ, us-east-2, **20 GiB gp3 with the included 3000 IOPS / 125 MiB/s and no extra purchased performance**. Do not ask Joe to reconfirm these storage choices. Checking the newly created local instance against these values later is deployment acceptance, not a pending teammate decision. No increase beyond 20 GiB, performance add-on, Multi-AZ substitution or automatic capacity growth is authorized by this plan.

## Concrete resource and configuration checklist

| Resource | Quantity / proposed identity | Configuration and decision |
| --- | --- | --- |
| Separate RDS DB instance | 1, `tcss562-sync-rds-mysql` | Confirmed engine/version/class/topology/storage/region above; port 3306; private access; encrypted; no Aurora modification or data migration |
| DB subnet group | Reuse 1 suitable existing approved group; otherwise separately approve 1 new group | Same application VPC, at least two suitable AZ subnets despite Single-AZ DB; record selected AZ/group/subnets; preserve old group's configuration |
| New DB security group | 1 proposed RDS-only group | Inbound TCP 3306 only from existing application Lambda SG; verify routes/NACLs/DNS and application SG egress; no public CIDR ingress or public DB |
| DB parameter group | Engine default `mysql8.4` family if compatible; custom group only for explicitly reviewed changes | Confirm category-1 semantics; category-2 settings may remain defaults and be recorded; never copy an Aurora parameter group |
| New database | 1, `tcss562_sync_rds_v1` | Explicit approved charset/collation; two canonical InnoDB tables; no source-record uniqueness/deduplication |
| Runtime database accounts | 3, `tlq_prepare_rds`, `tlq_load_rds`, `tlq_query_rds` | Separate own passwords, REQUIRE SSL and compatible authentication; proposed `%` account host matches current code and private SG boundaries; no master/runtime mixing |
| Application Secrets | 3, `tcss562-sync/rds-v1/prepare`, `/load`, `/query` | Distinct new Secrets, exact suffix ARNs captured later; JSON username/password contract; each function role reads only its own Secret; retain old Aurora Secrets |
| Administrator credential | 1 separate new local administrator identity | Existing approved secure bootstrap; if RDS-managed master password is selected, allow for its additional managed Secret and dependent service permissions; never share the master Secret with runtime |
| Public CA trust configuration | Reuse public truststore only after checking the new server CA | Each side validates its own endpoint/chain/expiry with VERIFY_IDENTITY; certificates and truststore bytes need not match Joe's |
| Secrets network path | Reuse suitable existing endpoint/route | Review exact new Secret/role allowances; no new NAT/proxy/endpoint assumed. New endpoint/AZ additions need a separate resource/cost decision |
| Lambda functions and roles | Reuse existing Transform, Prepare, Load and Query | No new function/URL/role proposed. Four code updates; only Prepare/Load/Query need approved database environment changes; preserve other settings |

The exact new endpoint, SG/subnet identifiers, Secret suffix ARNs and selected CA do not exist yet or have not been selected. They are local provisioning inputs, not requests for Joe's passwords/network identifiers. Do not fill them with old Aurora values. Existing host/schema/Secret/account constraints in `RoundTarget.java` must be honored; renaming them requires code/manifest review, not a fallback.

Backup retention, maintenance/upgrade timing, monitoring and any customer-managed key must be chosen/recorded locally before the administrator submits a concrete creation request. They do not require identical teammate identities/resources. Storage autoscaling beyond the agreed 20 GiB must remain disabled, even if a console default offers it.

## Three parameter categories

### 1. Affects business results: must be explicit

| Setting or contract | Required treatment |
| --- | --- |
| Effective input/connection charset and server/database/table/column charset/collation | Explicitly establish compatible text conversion and grouping/comparison semantics. Do not infer matching semantics merely because both use MySQL defaults |
| Relevant global and actual JDBC-session SQL mode | Explicitly review regex-string escaping, strict INSERT/coercion/warning and CAST behavior. Current canonical SQL is incompatible with NO_BACKSLASH_ESCAPES and the RDS runtime rejects it. Full mode strings need not be byte-identical if differences are shown irrelevant and compatibility is explicitly agreed |
| InnoDB table/default engine and transaction/commit contract | InnoDB is already required by the runtime, not an open choice of engine. Preserve one transaction per batch, acknowledged commits and failure-stop/no uncertain retry |
| Exact DDL, amount regex/DECIMAL conversion, grouping labels, null/empty/string treatment and duplicate retention | Use unchanged canonical SQL and field contracts; do not normalize case, alter amount rules or introduce unique source keys |

These facts must be established before business schema creation/validation. An effective engine default may ultimately satisfy them, but the word "default" alone is insufficient evidence. Actual charset/collation/SQL-mode values remain the teammate-facing unresolved items. No comparison of passwords, authentication material or certificates is part of business equivalence.

### 2. Defaults are acceptable: record actual values

Use current engine defaults initially, without waiting for Joe to choose every value. Record their effective values, parameter sources and any user overrides after separately authorized creation; do not claim two unknown defaults are identical.

- Global/session/system time zone: current source date fields remain strings; the three business aggregates do not use timestamp conversion or `loaded_at`. Default time zones are acceptable if recorded. Handler epoch-ms timing is timezone-independent. Reclassify if timestamp/date conversion becomes part of a business contract.
- `lower_case_table_names`: current tables are referenced with fixed lowercase names, so a default is acceptable for this contract; record before creation because initialization behavior matters. Reclassify if mixed-case table identifiers/imports are introduced.
- Default isolation under the required exclusive serial client with Query only after committed Loads. Reclassify if concurrent writers/queries are introduced; do not infer the same guarantee for a future concurrent experiment.
- InnoDB dedicated-server/buffer pool/redo capacity, max connections, max packet, flush/binlog/durability defaults, and other non-semantic parameter overrides. Record formulas and effective values; adequate packet capacity and successful non-warning inserts remain runtime requirements.
- Parameter-group name/source, binlog/log/backup/monitoring settings, maintenance window and selected AZ. Names need not match Joe's. Retention and monitoring follow local safety/cost decisions rather than a requirement to reproduce another account's resource names.

These can materially affect **performance, recovery or availability** even when they do not change this successful serial workload's aggregates. Defaults are acceptable for initial functional work; a formal comparison must record/disclose material differences and agree whether to control them. This category is not permission to silently tune durability for speed or to mark unknown values as verified.

### 3. Independent secure connection settings: need not match Joe

Each side independently selects/manages endpoint, VPC/subnet/SG identifiers, account names, password/credential material, Secret names/ARNs, IAM identities/roles, key identifiers, CA certificates/trust chains and compatible authentication setup. Require private authorized connectivity, appropriate encryption, SSL-required runtime accounts and verified TLS hostname/chain/expiry. Use supported compatible protocol/authentication choices, never a downgrade to bypass a connection problem.

**Do not ask for equal passwords, credentials, Secret contents, private keys, certificates, CA identifiers or truststore fingerprints. Do not share them.** Our account names/Secret namespace must satisfy our own implemented guards; Joe can use his own account names and certificates. Safe TLS protocol/cipher and authentication-plugin metadata can be recorded for compatibility/performance context without exposing credential material.

`parameter-classification.review.json` records the categories. `target.review.json: joePending` now contains only category-1 business items; `defaultAndRecord` and `independentConnectionSettings` are separate. The current approved-settings file format still requires safe local global/session/schema observations after creation. Its `joeSettingsMatched` flag means agreement/compatibility of **business-result semantics**, not equality of all defaults or security material. Do not add passwords/certificates to that file. PENDING remains PENDING until the necessary evidence exists; no approval was fabricated here.

## Costs: saved quote basis, no fresh price query

Use the previously preserved official Ohio MySQL Single-AZ catalog, publication `2026-11-26T15:30:47Z`; this task did not refresh prices or inspect billing.

| Item | Estimate / scope |
| --- | --- |
| db.m7g.xlarge compute | $0.337 per billable instance-hour |
| 20 GiB gp3 allocation | $0.115/GB-month, approximately $2.30/month |
| Included 3000 IOPS / 125 MiB/s | No additional provisioned-performance charge; do not charge for all included IOPS/throughput |
| Illustrative 730-hour month | $246.01 compute + $2.30 storage = **$248.31/month** |
| Three application Secrets; possible RDS-managed master Secret | Separate Secret storage/API charges; master workflow determines whether there are three or four new Secrets. No new exact Secret price was queried or invented |
| Existing network endpoint | Reuse without adding endpoints/AZs avoids a newly proposed fixed endpoint resource, but existing fixed charges/data processing can continue |
| Other costs | Backup/snapshot excess, monitoring/logs, transfer, Lambda/client and taxes/discounts depend on actual choices and usage; not included above |
| Retained Aurora and old evidence resources | Additional continuing old compute/storage/backup/Secret costs may remain; no stop/delete is part of this plan |

The total is a **new-RDS compute+storage baseline**, not a full account bill or an instruction to run for 730 hours. Source catalog, SKUs/rate codes and saved evidence remain in [GP3_STORAGE_REVIEW.md](GP3_STORAGE_REVIEW.md). Historical Aurora durations/costs must not be presented as new RDS performance results.

## Minimum permission responsibilities

Prefer an existing authorized administrator performing provisioning and permission review, without adding developer infrastructure/IAM authority.

| Actor/task | Narrow action/resource requirement for a later authorized operation |
| --- | --- |
| Administrator: create new RDS | `rds:CreateDBInstance` for the proposed new DB identity; required metadata reads; tagging only if requested. Existing subnet/parameter groups need no creation action. Conditional new groups need separately reviewed group-creation actions |
| Administrator: new network resources if needed | Only new DB SG creation and the reviewed TCP 3306 rule/tag changes; reuse approved VPC/subnets/Lambda SG where suitable. No general EC2 modification grant to the developer |
| Administrator: secure Secret/account bootstrap | Only the approved three application Secret creations and, if chosen, RDS-managed master workflow/dependent key permissions under existing authority. Exact new runtime ARNs are bound after creation; do not treat this table as a self-sufficient IAM bootstrap policy |
| Runtime preparation account | CREATE/DROP on only the two fixed new-schema tables |
| Runtime Load / Query accounts | Load SELECT/INSERT and Query SELECT on only new-schema payments_raw |
| Runtime Lambda execution roles | Exact own application Secret `secretsmanager:GetSecretValue`; preserve necessary existing ENI/log permissions; conditional key permission only for the actual selected key. No master-Secret access |
| Deployment operator: four functions | `lambda:UpdateFunctionCode` and GetFunctionConfiguration/GetFunctionUrlConfig only for exact four Ohio functions |
| Deployment operator: three DB functions | `lambda:UpdateFunctionConfiguration` only for exact Prepare/Load/Query functions, not Transform |

Do not automatically add `iam:PassRole`: retaining the current Role and changing only reviewed environment values does not propose role assignment. If a future request actually assigns a role, separately review exact-role PassRole. No `lambda:*`, `rds:*`, `iam:*`, `secretsmanager:*`, `kms:*`, new AdminAccess, function creation, URL policy, concurrency or deletion grant is proposed. The prepared ZIP uses direct upload, not S3. API service-dependent provisioning permissions must be reviewed by the existing administrator against the actual creation options; no live permission completeness is asserted.

## Administrator: concrete Lambda permission handling

The prior denied operation is still `lambda:UpdateFunctionCode` on `arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-transform`. Only generic ACCESS_DENIED was retained; original AWS message/policy layer cannot be reconstructed. No code update, dry-run write or invocation is to be used as a permission probe.

1. Sign in under the existing approved administrator identity; confirm account 803964124311 and Ohio context. Operator checks use explicit tcss562-dev/us-east-2 and verified tlq-dev identity; do not use default/root or silently substitute identities.
2. IAM Console > Users > tlq-dev > Permissions: inspect actual attached/inline/group policies, current managed-policy versions, region/resource conditions and permissions boundary. Under existing administrator authority inspect relevant organization/session controls as needed. The local Transform policy's us-west-2 scope is a clue, not proof of live cause. A new Allow cannot override an explicit Deny; do not remove a boundary/SCP or edit a shared policy blindly.
3. Choose existing-administrator deployment if its current authority suffices, with no new developer grant. If developer delegation is separately approved, compare the **review-only** `lambda-operator-policy.REVIEW.json` with effective permissions and add only the missing approved statements to an appropriately scoped user-specific policy. Do not attach older broad lifecycle policies wholesale, create keys, or modify another user's/shared policy. Nothing in this file has been applied.
4. The review JSON contains exact function ARNs for `tcss562-sync-{transform,prepare-round,load,query}` code/metadata operations, and only `tcss562-sync-{prepare-round,load,query}` configuration writes, restricted to us-east-2. It intentionally omits GetFunction/code-download URLs, invocation, function/URL creation, AddPermission, PassRole and IAM writes. RDS metadata/Secret runtime permissions are separate responsibilities, not silently bundled into the Lambda policy.
5. An administrator may inspect an existing policy simulator under existing authority to review action/resource/region decisions. Do not grant simulator access to the developer automatically and do not treat simulation as proof of all SCP/service conditions or successful deployment. No simulation or permission test was run here.
6. Separately review each execution role's exact new own-Secret read and existing Secrets endpoint policy while retaining old rollback access. The operator's deployment permission and the function's runtime Secret permission are distinct. No human Secret retrieval is required for this review, and no broad KMS permission is a generic denial fix.
7. Prepare a saved, safe change record: approved policy/statement identifiers, exact function/action list, four current code hashes/RevisionIds and matched rollback artifacts, plus the allowlisted environment diff in `lambda-config.review.json`. Do not save passwords, raw environment dumps or auth/debug logs. After future authorization, the code operation is one guarded upload per function; wait for clear state and use a fresh RevisionId before configuration changes.
8. For DB-function environment changes, use the Console's environment editor to change only the reviewed DB/profile keys while retaining other variables and the current role/VPC/URL settings. An API Environment map replaces the whole map: never submit only the changed keys as if they were a patch. Any later automation must explicitly preserve the existing safe configuration without logging credential material. Resource scoping on UpdateFunctionConfiguration is **not a field-level guarantee**; the reviewed diff supplies the operational boundary.
9. After later approved changes, read code/config/URL state without invoking Prepare. Stop on denial, drift, uncertainty or unavailable resources; do not expand permissions/retry/roll back automatically. Only a separately authorized 1K round follows the completed pre-Prepare checks in IMPLEMENTATION.md.

This task approves none of those future changes. The denial remains unresolved until administrator review/action and subsequent authorized metadata/deployment establish otherwise. Current package hashes, runtime behavior, batch/timing contracts and all old resources/evidence remain unchanged.
