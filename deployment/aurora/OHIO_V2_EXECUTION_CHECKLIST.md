# Single-window Ohio v2 upgrade checklist

## Current execution sequence override - generated Prepare Secret

The consolidated [administrator operations](v2-admin/README.md) supersede the older unresolved private-entry gate and manual bootstrap rows below. The existing Init role is confirmed present with RuntimeOnly only and no boundary; do not repeat that check. Restore only temporary tcss562-sync-init with AuroraV2InitHandler, exact temporary master/Prepare Secret reads, and an additional exact Init-role/Prepare-Secret endpoint statement. Secrets Manager generates the password. After initialize-v2 and verify-v2 succeed, revoke temporary IAM and the temporary endpoint statement, then delete Init. Preserve original endpoint rules, RuntimeOnly, all old data and the permanent Prepare-own-Secret statement. Local new-handler tests passed (10 doubles); live initialization remains unexecuted. No Aurora start or cloud writes were performed. Use the linked dependency order instead of the historical rows for future execution.


Administrator review packet: [v2-admin/README.md](v2-admin/README.md). It classifies the 19 denied reads into three mandatory resource-name/binding checks and sixteen skippable unchanged-setting checks, and contains one-function role/Secret fragments plus an endpoint policy with all original statements preserved and one narrow addition. The exact preparation Secret ARN remains unresolved. There is NO verified executable existing administrator SQL entry; historical Init was removed, and its retained role is not itself an entry. The next action is read-only Console inspection of that existing carrier role, not Aurora start or bootstrap. No new permission/deployment framework or cloud change was introduced.

Prepared from actual read-only AWS observations on 2026-11-13, approximately 21:47-21:48 UTC, plus the endpoint-policy supplement. No Aurora start, Lambda invocation, SQL execution, secret-value retrieval, policy change, deployment, or other cloud write was performed. No local test suite or real-MySQL validation was repeated. This is the consolidated execution plan after the remaining gates are resolved and writes are separately authorized.

## Completed preparation and rollback backup

The exact profile `tcss562-dev` / region `us-east-2` was rechecked against account `803964124311` and `arn:aws:iam::803964124311:user/tlq-dev`. No default/root identity was used.

Backup directory: `test-output/ohio-v2-readonly-20261113`.

| Existing function | Code backup | Environment backup | Current binding |
|---|---|---|---|
| `tcss562-sync-transform` | `functions/transform/rollback-code.zip` | Complete; no variables present | No database/VPC |
| `tcss562-sync-load` | `functions/load/rollback-code.zip` | Complete explicit safe-variable projection | `tcss562_sync.payments_raw` |
| `tcss562-sync-query` | `functions/query/rollback-code.zip` | Complete explicit safe-variable projection | `tcss562_sync.payments_raw` |

Each ZIP is a copy of an existing local artifact whose SHA-256 matches the live Lambda `CodeSha256` byte for byte. These are verified backups of the currently deployed code, not guesses based on a source commit. No code-download or authorization URL was requested. Each function folder also contains configuration, its exact RevisionId/code hash, restore-environment JSON, and the readable Function URL settings. The public truststore options were reconstructed only after an exact-value boolean comparison; no arbitrary environment values or secret values were retrieved. The environment-name coverage check found no uncaptured variable names.

Load/Query live code SHA-256 (base64): `2nuzLuaIb56P54xMYtmUzHuqnLjhTxlI3CvaZHvAnh0=`. Transform live code SHA-256: `SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY=`. All three were Active / LastUpdateStatus Successful, Java 21, x86_64, 512 MiB, 30 seconds, AWS_IAM / BUFFERED. Do not infer a published rollback version or alias: those reads were denied.

The new candidate is `test-output/aurora-round-v2-validated-20261113-8b65797a/lambda-v2.zip`, 17,661,928 bytes. It contains the exact locally validated JAR hash `62e11aebbce6004e3cc5816baed82a43c88c9a12f3d67824477040adfa38e607`; its provenance and SHA-256 manifest are beside it. Local functional validation is passed, not an Aurora/IAM test or benchmark. Do not upload the older `test-output/aurora-deploy/lambda.zip`: that file is the old-cloud rollback code.

## Existing infrastructure to reuse unchanged

| Resource | Observed value |
|---|---|
| Cluster / writer | `tcss562-sync-aurora` / `tcss562-sync-writer`; BOTH STOPPED |
| Engine / class | `8.4.mysql_aurora.8.4.10` / `db.t4g.large`; one writer, no reader |
| Protection | Encrypted, private, deletion protection enabled, seven-day retention |
| Existing stacks | `tcss562-sync-foundation` and `tcss562-sync-infra`, both CREATE_COMPLETE |
| VPC | `vpc-064db30f86f55ef36` |
| Application subnets | `subnet-0e2f2a32aa80c0f5f`, `subnet-0bc4a5d74fc15d7c9` |
| Application SG / database SG | `sg-0eb53de41b6e5211c` / `sg-007c10a6d2277db10` |
| Existing Secrets endpoint / SG | `vpce-0af3bbbb027193da6` / `sg-0df3cb0fc0f749ab3` |
| Endpoint state | Available, private DNS enabled, same two subnets |

The observed rules allow application-SG TCP 3306 to database-SG and application-SG TCP 443 to the endpoint-SG. The endpoint ingress independently confirms that 443 path. No public database ingress, second Aurora cluster, new VPC, NAT, Proxy, S3 flow or new deployment framework is needed for this design. These are control-plane checks, not a live JDBC/TLS connectivity test against the stopped database.

## Mandatory new finding: Secrets endpoint authorization

The existing endpoint policy admits only the old Load, Query and Init execution roles and old application/master-secret resource scopes. Exact old Load/Query role and secret ARNs were confirmed present in that allowlist. The proposed `tcss562-sync-prepare-round-role` and preparation secret are not covered.

After the exact new role and secret ARNs are verified, append ONE separate Allow statement to the EXISTING endpoint policy: `secretsmanager:GetSecretValue`, only the exact preparation secret ARN, conditioned on `aws:PrincipalArn` equal to the exact preparation role ARN. Preserve every old statement. Do not append the new role to the existing statement, because that statement also covers master-secret resources. Do not replace the whole policy with the standalone draft.

The original endpoint policy is backed up at `network/endpoint-policy.json`. `prepare-endpoint-allow-statement.DRAFT.json` in the backup directory is a review fragment with an unresolved exact-secret-ARN placeholder, not an executable policy. It has not been applied. The preparation role still needs its own matching exact-secret IAM permission; an endpoint Allow does not replace IAM. Record the same policy change in the existing CloudFormation-managed configuration before any later stack update can overwrite it; do not recreate the endpoint or submit a broad infrastructure update.

## Gates before the one authorized execution window

1. **Administrator resolves the read-only gaps once in Console.** Twelve Lambda reads were denied: concurrency, resource policies, versions and aliases for the three old functions. Four old Load/Query role-policy listing reads were denied. Reads for the proposed preparation function, role and secret were also denied. AccessDenied does not establish absence. Verify proposed names and existing auxiliary settings before creating or changing anything. Keep old roles, concurrency, policies, aliases and published versions unchanged; the application upgrade only needs code plus DB_NAME. Broad new developer read permissions are not a prerequisite if the administrator can perform these checks.
2. **Confirm the private administrator SQL entry.** No live SQL connection or SQL database/user/grant inventory was performed. Control-plane APIs cannot establish whether `tcss562_sync_v2` or `tlq_prepare_v2` already exists. The database is private and 3306 is limited to the application SG; a laptop/MySQL client is not a demonstrated path. Confirm an already authorized private administrator session before scheduling bootstrap. If none exists, stop and separately review a one-time administrator entry; do not open public access, rerun old Init, or give the runtime Prepare/Load/Query identities bootstrap powers.
3. **Separate authorization for writes/start.** Aurora remains stopped. Starting it, database/user/grant creation, IAM/secret/endpoint-policy changes, new-function creation, app updates and correctness writes are future operations. This checklist does not authorize or execute them. Recheck the explicit expected identity and compare the old functions' current code hashes/RevisionIds with this backup before updating; stop if they drift.

## One execution window, in dependency order

| Order | Owner / action | Exact limit or acceptance gate |
|---:|---|---|
| 1 | Administrator starts the EXISTING cluster, only after explicit authorization | Wait for the exact existing cluster/writer to be Available; do not create infrastructure or a replacement cluster. |
| 2 | Administrator confirms v2 names unused through the approved private SQL session | Preserve all `tcss562_sync` objects/rows. If a proposed v2 name already exists, stop and review rather than silently reusing or deleting unknown data. |
| 3 | Administrator creates `tcss562_sync_v2` and the two canonical tables once | Review `01-v2-database-and-tables.REVIEW.sql` in the backup directory. It uses the validated `utf8mb4_0900_ai_ci` baseline and exact first two teammate DDL statements; no old database name is a target. Review live SQL mode/engine before execution. No automatic DDL retry. |
| 4 | Administrator securely creates `tlq_prepare_v2@%` with REQUIRE SSL and applies table grants | Password stays in the secure administrator/secret workflow, not command text or saved SQL. Review `02-v2-table-grants.REVIEW.sql`: Prepare CREATE/DROP on only two v2 tables; existing Load SELECT/INSERT on v2 payments; existing Query SELECT on v2 payments. Preserve old grants for rollback. |
| 5 | Administrator creates/verifies preparation secret and dedicated execution role | Secret name `tcss562-sync/prepare-v2`, username `tlq_prepare_v2`; role proposed name `tcss562-sync-prepare-round-role`. Exact-secret GetSecretValue only plus reviewed Lambda trust, VPC ENI and logging permissions. No master-secret permission, user management or database-wide DDL in runtime identities. |
| 6 | Administrator appends the narrow endpoint Allow above | Exact new role and secret only, preserving all existing entries. Review and record the existing-stack policy drift/change; no endpoint replacement. |
| 7 | Administrator deploys `tcss562-sync-prepare-round` from the verified candidate ZIP | Handler `edu.uw.tcss562.tlq.RoundPrepareUrlHandler::handleRequest`; Java 21/x86_64/512 MiB/30 seconds/concurrency 1; same existing application SG/subnets/writer; DB_NAME=tcss562_sync_v2, DB_TABLE=payments_raw, exact preparation secret, VERIFY_IDENTITY and the public truststore options. No DB_USER/DB_PASSWORD/MASTER_SECRET_ARN environment variables. |
| 8 | Administrator configures the new AWS_IAM / BUFFERED Function URL and caller access | Exact-function lambda:InvokeFunctionUrl and lambda:InvokeFunction grants; no anonymous access. Existing app URLs/policies are retained. If developer-driven readiness reads are required, add GetFunctionConfiguration/GetFunctionUrlConfig only for this exact new function, or have the administrator supply the verified Console metadata; do not grant broad account inventory access. |
| 9 | Authorized operator updates existing Load and Query once, with no clients running | Upload the verified candidate ZIP and change ONLY DB_NAME to `tcss562_sync_v2`, preserving every other verified setting and application secret ARN. Wait for both successful updates. Transform is unchanged. Use the staged ZIP directly in Console; do not use the old-package helper path, which also writes concurrency/log settings. |
| 10 | Authorized operator performs Ohio correctness validation | Single Bash entry invokes Prepare once outside the batch loop, then all Transform/Load batches, then three queries. Check full 1K, every group and round replacement before 10K. No Load/uncertain-commit retry; no overlapping rounds. This is cloud functional validation, not a benchmark. |

The one-time bootstrap table creation permits precise table-level grants before the first round; the runtime preparation then rebuilds only `tcss562_sync_v2.payments_raw` and `tcss562_sync_v2.loaded_destination_objects` once per round. It never creates/deletes a database. The tracker remains unwritten. `run_id` remains provenance, while formal queries scan only the v2 table. No old-data backfill or migration is needed.

## Rollback and evidence

On a partial update or failed/uncertain round, stop the client and retain evidence/lock. Reconcile commits before any recovery write. Rollback restores BOTH the archived old code ZIP and that function's exact environment after checking its current revision. `restore-environment.json` is annotated evidence: restore its `Variables` object only, not the whole annotated document, and do not pass the read-only configuration snapshot wholesale as an update request. DB_NAME alone cannot bypass the new application's v2 target guard. Leave old database rows and all prior function policies/concurrency/aliases untouched. Reverting any new endpoint statement/caller grant, if needed, is a separate authorized change that must preserve original policy statements.

The backup manifest proves local artifact integrity and code-hash equality at inspection time; it is not a database backup or a guarantee that settings cannot change afterward. No Secret contents, arbitrary environment values, auth/debug logs or code-download URLs are archived. Denied reads and unresolved SQL/private-entry gates remain explicit; overall deployment preflight is not labeled fully passed.
