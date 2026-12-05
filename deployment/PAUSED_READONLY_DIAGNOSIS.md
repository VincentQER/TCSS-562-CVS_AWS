# Paused rollout: read-only database and permission diagnosis

## Subsequent user-provided policy review

The current-policy investigation is now closed; see [administrator review](rds-mysql-alignment/LAMBDA_PERMISSION_REVIEW.md). Missing Ohio Transform code-update Allow is established from supplied policies; no group/boundary and no organization membership were reported. No repair is applied. The historical observations and original-message evidence gap below remain unchanged.

## Status and evidence (2026-11-26)

The rollout remains PAUSED. This diagnosis performed only exact-identity STS verification, RDS metadata/orderability reads, local evidence review and downloads of public AWS documentation/prices. No cloud write, IAM change, instance start, code deployment/retry, SQL, Prepare, data test, benchmark, rollback or lock deletion occurred. Custom handler timestamps remain the measurement design; SAAF is not integrated and cross-environment clock error is unmeasured.

Fresh evidence: `test-output/paused-readonly-diagnostic-20261126T190252Z-2a5ff9e4`. Identity was verified as account `803964124311`, exact ARN `arn:aws:iam::803964124311:user/tlq-dev`, explicit profile `tcss562-dev`, resource region `us-east-2`. `diagnostic-summary.json`, `cluster.json`, `writer.json`, both orderability responses, `candidate-comparison.json`, `price-evidence.json` and `denial-evidence-review.json` preserve the observations. These do not authorize any next write or test.

## Live engine, writer and orderability

| Observation | Returned value |
| --- | --- |
| Cluster | `tcss562-sync-aurora`, `available`, provisioned |
| Engine/version | `aurora-mysql` / `8.4.mysql_aurora.8.4.10` |
| Writer | `tcss562-sync-writer`, `available`, `db.t4g.large`, `us-east-2a` |
| Topology | One member, confirmed writer; no reader |
| Parameter groups | Cluster and instance use `default.aurora-mysql8.4`; in sync |
| Writer pending modifications | Empty object |
| Cluster pending-modification projection | Null/omitted; no invented pending change |
| Security/retention | Private instance; encrypted storage; seven-day backup retention |
| Storage type | API projection returned null; do not silently claim this was an explicit Standard response |

`DescribeOrderableDBInstanceOptions` was called for the exact current Aurora MySQL engine version in Ohio. `db.m7g.xlarge` was absent. A second query for `aurora-mysql` + `db.m7g.xlarge` without an engine-version restriction returned an empty list. Thus **no `db.m7g.xlarge` Aurora option was returned in us-east-2, for the current version or across the versions exposed by that query**. This is not a transient-capacity reservation or a guarantee about future offerings. General RDS MySQL class support must not be substituted for Aurora support. AWS documents [Aurora engine/class support](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Concepts.DBInstanceClass.SupportAurora.html) and [regional support queries](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Concepts.DBInstanceClass.RegionSupportAurora.html).

All candidates below were returned for the exact engine version and include the writer's `us-east-2a` availability zone. Full class lists are preserved in `orderable-current-engine.json`; this table selects practical non-burstable sizes rather than listing every very large instance.

## Non-burstable alternatives and price basis

USD per instance-hour, public On-Demand Aurora MySQL, US East (Ohio), compute only:

| Candidate | vCPU | RAM | Aurora Standard | Aurora I/O-Optimized |
| --- | ---: | ---: | ---: | ---: |
| `db.r6g.large` | 2 | 16 GiB | $0.260 | $0.338 |
| `db.r6g.xlarge` | 4 | 32 GiB | $0.519 | $0.675 |
| `db.r7g.large` | 2 | 16 GiB | $0.276 | $0.359 |
| `db.r7g.xlarge` | 4 | 32 GiB | $0.553 | $0.719 |
| `db.r8g.large` | 2 | 16 GiB | $0.276 | $0.359 |
| `db.r8g.xlarge` | 4 | 32 GiB | $0.552 | $0.718 |
| `db.r6i.xlarge` | 4 | 32 GiB | $0.580 | $0.754 |

Source: [AWS public regional AmazonRDS price catalog](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-2/index.json), publication `2026-11-26T15:30:47Z`, catalog version `20261126153047`, retrieved `2026-11-26T19:04:07.528995+00:00`. Catalog SHA-256: `eb4dc63e4c13621f6517ba1751eb37a1820a9db0b65b19606dece3e6017434b2`. `price-evidence.json` preserves SKU, rate code, effective date, unit, engine, region and usage type for each price. `candidate-comparison.json` selects only `InstanceUsage` and `InstanceUsageIOOptimized`, excluding `UnusedBox` capacity-reservation charges. The raw public catalog is preserved, not account billing data.

These rates exclude storage, Standard I/O, backups beyond included allowances, transfers, monitoring, Secrets/endpoints, taxes, discounts and credits. They are not total account cost or a monthly commitment. I/O-Optimized has different storage/I/O economics; listing both compute rates does not propose changing storage mode. See [Aurora pricing](https://aws.amazon.com/rds/aurora/pricing/) and [hardware specifications](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Concepts.DBInstanceClass.Summary.html).

For context, the current burstable `db.t4g.large` catalog rate is $0.146/hour Standard or $0.190/hour I/O-Optimized, before any CPU-credit-related charges. It is not a non-burstable comparison candidate. A lower-cost two-vCPU candidate is `db.r6g.large`; a four-vCPU Graviton3 candidate for team discussion is `db.r7g.xlarge`. Neither is declared an agreed replacement. Large and xlarge candidates differ in vCPU/RAM; matching a size suffix across M and R families does not align hardware. If the teammate actually uses RDS MySQL rather than Aurora, first resolve the engine difference; this proposal does not authorize engine migration.

## What the saved AccessDenied evidence proves

The failed operation can be identified from the saved deployment intent and caller receipt:

- Operation/API: CLI `lambda update-function-code`, IAM action `lambda:UpdateFunctionCode`.
- Target: `arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-transform`.
- Caller: verified `arn:aws:iam::803964124311:user/tlq-dev`.
- Attempt count: one; supplied RevisionId `b070ba5e-e0b8-4321-895f-25ed874aeeb4`; ZIP SHA-256 `67909ac87ef815215e8a30c89e87447f736021b6716b69d23584af1c246f3668`.
- Saved error: `deployment-stop.json` has the wrapper classification `ACCESS_DENIED`.
- Outcome: saved post-attempt read-only reconciliation confirmed all three code hashes and RevisionIds unchanged, Active/Successful. No accepted deployment or data invocation is evidenced.

**The precise AWS-returned reason is not retained.** The wrapper captured CLI stderr in memory, matched `accessdenied` or `access denied`, then discarded the original string and saved only the generic classification. Original AWS error code, message, request ID and policy layer are absent. Do not invent a quote, assert a specific AWS exception spelling, or claim the message said "no identity-based policy allows" or "explicit deny". It cannot be established whether the denial came from an absent Allow, explicit Deny, boundary, SCP, session policy or another applicable control. No update was repeated to probe this gap; no CloudTrail was added or queried.

A relevant local policy observation, **not a proven live root cause**: `deployment/iam/tlq-dev-transform-deploy.json` scopes Transform code updates to `us-west-2`, while `deployment/iam/lifecycle/developer-functions.review.json` scopes Ohio code writes to Load/Query. These files are review/history, not a fresh inventory of actual user/group policies, current managed-policy versions or organization controls. AWS [access-denied guidance](https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot_access-denied.html) distinguishes those policy layers. The administrator must inspect effective context under existing authority; a new Allow is not guaranteed to repair a Deny.

## Minimum administrator handling plan: no permission expansion performed

Prefer an already authorized administrator performing the later, separately approved code update and database change directly, with **no new developer grant**. No IAM attachment, policy edit, new role or wildcard grant is needed for this diagnosis. The following identifies action/resource requirements for review, not policy application:

| Later operation | Minimum relevant write action | Exact resource / handling |
| --- | --- | --- |
| Repair the denied Transform code-only path, if developer delegation is separately approved | `lambda:UpdateFunctionCode` | Only `arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-transform`; retain Ohio requested-region restriction and RevisionId guards |
| Complete the intended code-only release under existing effective authority | `lambda:UpdateFunctionCode` | The existing exact Ohio Load and Query function ARNs as well; no new grant assumed necessary and no write permission claimed verified for them |
| Resize the existing writer, only after separate change approval | `rds:ModifyDBInstance` | Only `arn:aws:rds:us-east-2:803964124311:db:tcss562-sync-writer`, performed by existing administrator; no developer RDS write grant |

Function `GetFunctionConfiguration`/`GetFunctionUrlConfig`, RDS `DescribeDBClusters`/`DescribeDBInstances` and `DescribeOrderableDBInstanceOptions` are the relevant read checks; their successful scoped use is already evidenced. Do not replace this with broad `lambda:*`, `rds:*`, AdministratorAccess, function creation, configuration/URL/concurrency writes, Secret reads or IAM administration. Code-only ZIP upload with no role/configuration change does not call `iam:PassRole`. No S3 permission is needed for the prepared direct-upload ZIP. See [Lambda authorization actions](https://docs.aws.amazon.com/service-authorization/latest/reference/list_lambda.html) and [UpdateFunctionCode](https://docs.aws.amazon.com/lambda/latest/api/API_UpdateFunctionCode.html).

An administrator using existing Console/effective-policy inspection should check the caller's actual identity/group policies, current policy versions, region/resource conditions, boundary, relevant organization/session controls and any explicit Deny. Record only action, exact resource, decision category and safe policy identifiers; avoid credentials, raw authentication logs or authorization URLs. An existing simulator may assist under the administrator's current authority, but it is not a deployment probe and cannot guarantee a successful service call. No simulator or IAM enumeration was run here. Do not attach older broad lifecycle policy drafts wholesale to solve this one denied code update.

`rds:ModifyDBInstance` can modify more than instance class: exact-resource scope alone is not a class-only field restriction. Enforce the reviewed class-only request operationally; do not invent an IAM condition that guarantees only that field changes. Extra role-passing/tagging/password/monitoring features are outside the proposed request. See [RDS authorization reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_rds.html).

## Database change proposal: review only, do not execute while paused

1. Agree with the teammate on engine/product/version, exact non-burstable class, vCPU/RAM/processor generation, storage configuration, region, writer/reader topology, parameter groups and effective defaults, dataset/SQL/collation, client location, cold/warm/cache conditions and repetition/timing boundaries. `db.m7g.xlarge` cannot be the target returned for this Aurora/region combination. A choice such as `db.r7g.xlarge` remains provisional until both sides agree.
2. Obtain separate authorization for the exact class, maintenance timing and brief outage. Preserve current metadata and existing recovery evidence/backup policy; creation of a new snapshot would require its own authorized resource action and is not performed or required by this diagnosis. Freshly confirm no active client or unresolved round lock. Current single-writer/no-reader topology does not provide a reader on which to rely for uninterrupted resize.
3. The existing administrator reviews one in-place `ModifyDBInstance` request targeting `tcss562-sync-writer`, changing only `DBInstanceClass` plus the explicitly agreed apply timing. Do not recreate the cluster/database, change engine/version, storage, credentials, endpoints, networking, parameter groups, roles or business SQL. AWS documents an outage for an instance-class change; this is a writer-instance modification, not a cluster-class change. [Aurora modification guidance](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/Aurora.Modifying.html).
4. Do not bundle unrelated pending changes. The writer currently reports an empty pending-modification object; recheck before any future action because immediate application can interact with other pending work. Treat timeout/uncertain acceptance as a stop and reconcile through reads, never an automatic second modification.
5. After the separately authorized change, use only reads to confirm class, exact engine/version, availability, parameter apply status, topology, encryption/private setting and pending modifications. Preserving a default parameter-group name does not imply all memory-dependent effective defaults remain identical after resizing; record those differences when agreeing the comparison protocol. Keep all Prepare/Load tests paused until separately resumed.
6. Reverting the class, if desired, is a separate administrator change requiring authorization and another availability/outage review, not an automatic rollback. No existing test data is deleted. Once hardware alignment and the denied deployment path are resolved, the user must explicitly resume the timing rollout and decide the single 1K trial. No new trial has started under either the old or proposed database configuration.

## Search and action record

The `smart-search` registry preflight `opencli list -f yaml` failed because OpenCLI is not installed; no OpenCLI site query or AI-summary source was used. Fallback used AWS official sources only: two web searches (Aurora instance support; Ohio Aurora pricing), direct official-document reads, and one public Ohio price-catalog download. Account reads were one exact-identity STS call, cluster/writer descriptions, the exact-version orderability query and one M7g all-version orderability query. All pause constraints remain in force.
