# Single Ohio v2 upgrade on the existing Aurora cluster

Current operational checklist: [Single-window Ohio v2 execution checklist](OHIO_V2_EXECUTION_CHECKLIST.md), based on the 2026-11-13 authorized read-only audit. Old function code/environment backups are verified, Aurora and writer are stopped, and the existing Secrets endpoint policy needs a separate exact preparation-role/secret Allow. Some reads were denied and SQL bootstrap access is unverified. This current checklist supersedes earlier suggestions that the identity/backup work has not been performed or that the endpoint can be reused without a policy amendment. No cloud write or test rerun occurred.

Status: necessary local implementation completed; cloud deployment and database bootstrap NOT executed. Candidate package: `test-output/aurora-round-v2-validated-20261113-8b65797a/lambda-v2.zip` (17,661,928 bytes), with SHA-256 manifest and new-test evidence beside it. The pre-upgrade local JAR is preserved separately; this is not a downloaded cloud rollback artifact. Seven new Java tests and seven new Python/Bash tests passed with doubles; old suites and real MySQL workloads were not rerun. Packaging used `mvn -o -DskipTests package`. The approved target is the existing Ohio Aurora cluster, with a new database `tcss562_sync_v2`. No second Aurora cluster, new VPC, data migration, or deletion of old data is proposed. Every cloud write still requires later explicit authorization. Current observed Aurora state is stopped; the read-only audit and remaining permission gaps are summarized in the operational checklist above.

The real local Prepare/Load/Query scenario has since passed two consecutive rounds (998 then 9,998 rows), independent CSV comparison of every group, first-round removal, and a controlled preparation failure with no downstream requests. It remains local functional validation only. The candidate above was refreshed from the exact tested JAR without rebuilding/retesting; the older candidate remains preserved. Its provenance and SHA-256 manifest are beside the ZIP.

The first actual cloud action is the explicit read-only `aws sts get-caller-identity --profile tcss562-dev --region us-east-2` gate, requiring account `803964124311` and `arn:aws:iam::803964124311:user/tlq-dev`. It has not been executed in this report-review session and does not require an Aurora start. After that, capture old application rollback metadata before any separately authorized write.

## Implemented local changes

| File | Concrete change |
|---|---|
| `RoundPrepareUrlHandler.java` | Dedicated Function URL handler for one explicit preparation request. Only accepts `operation=prepare` and `acknowledgeDdlAutoCommit=true`, with a tracing run header. Rejects extra request fields, SQL, identifiers, duplicate JSON keys and unsafe configuration. |
| `RoundDatabase.java` | Separate fixed cloud target `tcss562_sync_v2`; rebuilds only `payments_raw` and `loaded_destination_objects`. The local constructor remains fixed to `tcss562_round_it`. Wrong database catalogs fail before any DROP. |
| `MysqlConnectionFactory.java` | Preparation connection works while tables are absent, requires TLS VERIFY_IDENTITY, a secret, username `tlq_prepare_v2` and authenticated identity `tlq_prepare_v2@%`. Application target guard now accepts only `tcss562_sync_v2.payments_raw`. |
| `tlq-round.sh`, `tlq-sync.sh`, `tlq_client.py` | Ohio mode accepts `--prepare-url`; performs exactly one IAM-signed preparation call outside the batch loop. Requires `tcss562-dev`, Ohio signatures for all four URLs, and exact STS identity `arn:aws:iam::803964124311:user/tlq-dev` / account `803964124311` before each signed call. A mismatched/lost preparation acknowledgement stops the round without retry. |
| `deploy.py` | Existing Load/Query deployment settings now bind `DB_NAME=tcss562_sync_v2`. No new deployment framework or automatic bootstrap action was added. The historical Init branch remains bound to the old database and must not be used for this upgrade. |

Load and Query already use the locally verified teammate DDL/query contract in `src/main/resources/aurora/payment_aggregates.sql`; this upgrade does not change that file, Transform conversion rules, batch transaction behavior, or source-duplicate retention. Formal queries are the overall, state, and hospital COUNT/SUM SELECTs, with their original labels and without a run filter. `run_id` and input-basename-plus-batch `source_object_key` remain provenance only. The object tracker is created but not written.

The preparation secret name is fixed to `tcss562-sync/prepare-v2`, in Ohio/account `803964124311`; Secrets Manager appends its usual ARN suffix. Its JSON contains username `tlq_prepare_v2` and the dedicated application password. A master secret ARN, plaintext credential environment variables, old database name, non-Ohio secret, or weaker TLS mode is rejected. The role must grant only the exact new secret ARN. No database master password is used by any round request, preparation function, or application function.

## One-time administrator and deployment checklist

The following consolidates all upgrade operations. Local packaging is complete; all administrator/cloud operations remain pending and are not a record of performed writes. Use a maintenance window with no clients. Any later authorized account action must use explicit `tcss562-dev` / `us-east-2` and verify the exact non-root identity above. IAM/database bootstrap and new preparation-function creation remain administrator operations, not inferred developer authority.

1. **Retain the existing deployment and data.** Archive the old Load/Query artifact and credential-free environment/settings for rollback before updating functions. Keep `tcss562_sync` and all its objects/rows unchanged. Verify the selected cluster is the existing `tcss562-sync-aurora`; do not run create-infra, create-foundation, cleanup, or old Init. If Aurora is stopped, starting it needs separate authorization.
2. **Create only the new database.** Through an authorized administrator connection inside the existing private network, check the name is unused, then execute the SQL below once. Do not use IF NOT EXISTS to silently reuse unknown data. The explicit collation matches the passed local validation; record Aurora engine version and SQL mode, and ensure the teammate regex is interpreted consistently (in particular, review NO_BACKSLASH_ESCAPES) before cloud correctness validation.
3. **Bootstrap the two new tables once.** Select `tcss562_sync_v2`, then execute only the first two CREATE TABLE statements from the canonical SQL resource. This permits exact table-level grants before the first pipeline. Do not change, copy, rename or rebuild the old tables. Each later pipeline still performs its own single preparation call before processing.
4. **Create the dedicated preparation application account.** Create `tlq_prepare_v2@%` with REQUIRE SSL through the administrator's secure password-binding workflow. Supply its generated application password only to that account and the dedicated secret. Do not put real passwords into this document, shell arguments, SQL history, build artifacts, Function URL payloads or logs. Existing `tlq_load@%` and `tlq_query@%` can be reused; their old grants/passwords/secrets remain unchanged. Apply the table grants listed below to the new tables only.
5. **Create the preparation secret and execution role.** In Ohio, create `tcss562-sync/prepare-v2` with that account's username/password, using the standard Secrets Manager key unless a separately approved key is needed. Create a dedicated preparation execution role (for example `tcss562-sync-prepare-round-role`) with Lambda trust, the existing reviewed VPC ENI/logging permissions, and GetSecretValue for only this new secret ARN. No master-secret, IAM-management or database-bootstrap authority belongs in it. Load/Query roles retain their existing application-secret access.
6. **Use the already staged candidate package.** Local packaging is complete; no rebuild or old-test rerun is needed unless source changes. The candidate ZIP contains the updated JAR and the reviewed public RDS truststore (trusted-certificate entries only), with layout `lib/client-sync-tlq.jar` and `rds-truststore.p12`. Check its staged SHA-256 manifest before later upload. The old local JAR and previous packages remain intact. No S3 upload path or generic packaging framework is added.
7. **Deploy one new preparation function.** Administrator creates `tcss562-sync-prepare-round` with the settings below, using the same existing cluster network/subnets and application security group. Create its IAM-authenticated buffered Function URL and grant the experiment caller lambda:InvokeFunctionUrl and lambda:InvokeFunction scoped to that exact function (with the appropriate URL-only IAM conditions). Do not use public/unsigned authentication. Verify the dedicated execution role and new secret binding before allowing invocation.
8. **Update existing Load and Query once.** Upload the new package, set DB_NAME to `tcss562_sync_v2`, and retain their existing approved writer host, application secret ARNs, VPC/TLS/runtime settings and AWS_IAM URLs. DB_TABLE remains `payments_raw`. Both functions must finish their updates before any client runs; partial updates stop the upgrade. For this upgrade, use Console to upload the staged `lambda-v2.zip` to the two existing functions. The existing `update-functions` helper now supplies v2 database settings but still reads `test-output/aurora-deploy/lambda.zip`; do not use it with that old package. No generic package-selection/deployment framework was added. Transform requires no business/code update.
9. **Perform a separately authorized Ohio correctness run.** Only after the complete cutover, use the Bash command below. Preparation is destructive only to the two v2 tables and is invoked once before the batches. Check full 1K then 10K counts and every aggregate group before formal experiments. Previously passed local tests and MySQL runs need not be repeated for this local implementation step; Aurora execution remains unverified.

One-time database creation (not executed):

```sql
CREATE DATABASE tcss562_sync_v2
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
```

After the two new tables and the dedicated account exist, exact table grants (not executed):

```sql
GRANT CREATE, DROP ON tcss562_sync_v2.payments_raw TO 'tlq_prepare_v2'@'%';
GRANT CREATE, DROP ON tcss562_sync_v2.loaded_destination_objects TO 'tlq_prepare_v2'@'%';
GRANT SELECT, INSERT ON tcss562_sync_v2.payments_raw TO 'tlq_load'@'%';
GRANT SELECT ON tcss562_sync_v2.payments_raw TO 'tlq_query'@'%';
```

Preparation has no CREATE/DROP DATABASE, INSERT, DELETE, UPDATE, ALTER, user-management or GRANT OPTION privilege. Indexes declared in CREATE TABLE need no separate INDEX grant. Load has no DDL privilege. Query is read-only. SELECT on the tracker is needed only for a separately authorized independent observer, not the runtime Query function. Do not add event deduplication or tracker writes.

Preparation-function deployment settings:

| Setting | Required value |
|---|---|
| Region/name | `us-east-2` / `tcss562-sync-prepare-round` |
| Handler | `edu.uw.tcss562.tlq.RoundPrepareUrlHandler::handleRequest` |
| Runtime/architecture/memory | Java 21 / x86_64 / 512 MiB |
| Timeout/reserved concurrency | 30 seconds / 1 |
| VPC | Existing reviewed project subnets and application security group; no new public DB path |
| Function URL | AWS_IAM / BUFFERED; exact-function caller grants |
| Log retention | 7 days, as in the existing reviewed project setup |
| DB_HOST | Existing Aurora writer endpoint from reviewed project infrastructure outputs |
| DB_NAME / DB_TABLE | `tcss562_sync_v2` / `payments_raw` |
| DB_SECRET_ARN | Exact ARN of `tcss562-sync/prepare-v2`; never a master/app Load/Query secret |
| DB_SECRET_REGION / DB_SSL_MODE | `us-east-2` / `VERIFY_IDENTITY` |
| JAVA_TOOL_OPTIONS | Existing public RDS truststore options pointing to `/var/task/rds-truststore.p12` |
| Forbidden credential environment entries | `DB_USER`, `DB_PASSWORD`, `MASTER_SECRET_ARN` |

## One round after the upgrade is authorized and deployed

Only this single Bash entry owns the entire round. Keep one operator/workstation and no other requests using these endpoints. Its repository lock covers preparation through the final Query, and is retained after any failure. Reserved concurrency 1 on the preparation Lambda is not a distributed whole-pipeline lock. A lost acknowledgement or partial DDL stops the round; reconcile it manually rather than automatically retrying or deleting the lock.

```bash
bash scripts/tlq-round.sh --csv 1K_RECORDS.csv --batch-size 200   --auth aws-iam --profile tcss562-dev --region us-east-2   --prepare-url "$prepare_url"   --transform-url "$transform_url" --load-url "$load_url" --query-url "$query_url"
```

Do not supply `--local-db-user` in Ohio mode. All four URLs must be Ohio Function URLs. The order is preparation once -> all Transform/Load batches -> overall/state/hospital Query. Application calls and preparation are synchronous, without automatic request retries. Local mode remains unchanged and fixed to localhost / `tcss562_round_it`; no remote JDBC client access is introduced.

The preparation acknowledgement binds run ID, database and teammate rules version before TLQ is allowed. It reports server preparation duration as `ddlElapsedMs` (including secret/connection/preflight work), also recorded as `preparationElapsedMs`. `preparationRequestElapsedMs` records its HTTP round trip. `tlqElapsedMs` covers application stages and orchestration; `totalElapsedMs` covers signed preparation through final Query. The final formal benchmark boundary remains a team decision. No local interactive times are reclassified as cloud benchmark results.

## Rollback and current limits

The old database remains intact; new formal queries can access only v2 through the application's fixed target guard. Rollback requires stopping the new client and restoring BOTH the archived old package and old DB_NAME binding. Changing DB_NAME alone cannot bypass the new v2 guard. Never invoke new round preparation against the old schema. No automatic data migration, cleanup or rollback is performed.

The implementation assumes the explicit preparation account `tlq_prepare_v2@%`, the fixed new secret name, and one exclusive experiment client. It does not include an automated administrator bootstrap or a new generic deployment framework. Secure account/secret creation, cloud IAM, function deployment and Aurora validation remain pending administrator action and separate authorization. Original local and Ohio reports, their archives, and existing Git history remain retained.
