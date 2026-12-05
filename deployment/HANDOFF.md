# TCSS 562 Client-Synchronous TLQ Handoff

## Memory-adjusted RDS 100K PASSED - 2026-11-29 UTC

Current checkpoint: test-output/rds-memory-100k-20261129-04/FINAL_REPORT.md and results.json. Run run-20261129T193139Z-458071eef0fb47c89605ffaaf1dabfea. Pre-run CSV SHA256 c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5 matches the historical 100K source. Exactly one authorized round, Prepare1, serial client concurrency1, 500 batches (499x200+198), no Load retry. Independent CSV Decimal verification passed 99998 records / USD15186617.30 / ALL overall-state-hospital groups1/56/136, including case-only hospital label equivalence under the inspected collation. Raw timing1003 records, samples T500/L500/Q3, handoff500, missing0/negative0. Round preparation-start through final Query validation 2767911.917000ms; Prepare handler 5970.058258ms; TLQ 2750143.552000ms. Full-precision Min/Max/Avg, raw records, hashes and per-round actual configuration evidence retained in the report directory. Four deployed function hashes/RevisionIds/configuration and RDS configuration remained unchanged before/after this round. Actual memory MB Prepare512/Transform1769/Load640/Query1024; the old 512 MB baseline and all reports remain preserved. Administrator performed only the four-function read-only concurrency snapshots; developer performed other reads and all data calls. No deployment, IAM/network/Secret/database instance change. Old Aurora, packages and all prior reports retained; final tables contain the 100K result. All requests completed, no local round lock, no further test. Custom timestamps NOT SAAF; cross-environment clock skew unmeasured and subsequent execution does not prove warm start.

## Renewed Windows session verified; 100K preflight STOPPED on concurrency read - 2026-11-29 UTC

Evidence: test-output/rds-memory-100k-20261129-03/FINAL_REPORT.md, preflight-summary.json and STOP.json. Exact tcss562-dev identity arn:aws:iam::803964124311:user/tlq-dev verified in us-east-2. Transform actual memory 1769 MB read successfully. Next lambda:GetFunctionConcurrency on the exact Transform ARN returned AccessDeniedException: no identity-based policy allows the action. Stopped immediately; RDS and remaining function configuration checks UNVERIFIED. Expected memory Prepare512/Transform1769/Load640/Query1024. CSV SHA256 c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5 matches prior completed 100K. No round lock, data round, Prepare/Load invocation, timing samples, AWS changes, retry, fallback or IAM modification. Previous successful results and all stopped attempts preserved. Resolve the read-only permission blocker before a fresh complete preflight; use a new evidence directory.

## Windows host 100K preflight STOPPED: expired session - 2026-11-29 UTC

Current evidence: test-output/rds-memory-100k-20261129-02/FINAL_REPORT.md, preflight-summary.json and STOP.json. Windows host profile tcss562-dev was found, but explicit us-east-2 STS returned session expired; exact tlq-dev identity could not be verified. RDS and actual Lambda memory remain UNVERIFIED. Required memory MB: Prepare512/Transform1769/Load640/Query1024; only local per-round expectations were changed. CSV SHA256 c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5 matches the previous completed 100K. Round lock present: False. Zero rounds/Prepare/Load/timing samples and no AWS changes or fallback. Preserve previous successful 100K and both stopped attempts. Renew the Windows AWS session, then use a fresh evidence directory and repeat all read-only preflight gates before the authorized single serial 200-record-batch run, Prepare once, no Load retry.

## Memory-adjusted 100K preflight STOPPED - 20261129T190032Z

Evidence: test-output/rds-memory-100k-preflight-20261129T190032Z/FINAL_REPORT.md and STOP.json. Required tcss562-dev Ohio STS identity check failed: The config profile (tcss562-dev) could not be found. Actual Lambda configuration and RDS status UNVERIFIED. Expected memory MB Transform1769/Load640/Query1024/Prepare512. CSV SHA256 c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5 matches the prior completed 100K. Zero rounds, Prepare/Load calls or timing samples; no AWS changes or fallback profile, no local round lock. Previous completed 100K report and raw evidence retained separately. Resume requires the named profile available/authenticated and fresh read-only preflight; then one authorized serial 200-record-batch round, Prepare once, no automatic Load retry.

## Single RDS 100K PASSED - 2026-11-27 UTC

Current checkpoint: test-output/rds-single-100k-20261127-01/FINAL_REPORT.md and results.json. Run run-20261127T052845Z-20305044639f483d811fb3057e9fab65. Pre-run CSV SHA256 c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5 matches the historical 100K source. Exactly one authorized round, Prepare1, serial client concurrency1, 500 batches (499x200+198), no Load retry. Independent CSV Decimal verification passed 99998 records / USD15186617.30 / ALL overall-state-hospital groups1/56/136, including case-only hospital label equivalence under the inspected collation. Raw timing1003 records, samples T500/L500/Q3, handoff500, missing0/negative0. Round preparation-start through final Query validation 2972741.540000ms; Prepare handler 5969.690606ms; TLQ 2954902.889000ms. Full-precision Min/Max/Avg, raw records, hashes and per-round actual configuration evidence retained in the report directory. Four deployed function hashes/RevisionIds/configuration and RDS configuration remained identical to the validated baseline before/after. No deployment, IAM/network/Secret/database instance change. Old Aurora, packages and all prior reports retained; final tables contain the 100K result. All requests completed, no local round lock, no further test. Custom timestamps NOT SAAF; cross-environment clock skew unmeasured and subsequent execution does not prove warm start.

## RDS subsequent two 1K and first 10K PASSED - 2026-11-27 UTC

Current checkpoint: test-output/rds-followup-sequence-20261127-01/FINAL_REPORT.md and results.json. The original initial RDS 1K remains separate. Both authorized subsequent 1K rounds passed 998 records / USD14493.04 / all groups1/36/1. Only then the first RDS 10K passed 9998 / USD1987117.96 / all groups1/51/5. Each new round used Prepare exactly once, 200-record serial batches (5/5/50), no Load retry. Raw timing sample counts T/L/Q were5/5/3,5/5/3,50/50/3; handoff5,5,50, no missing or negative values. Independent CSV Decimal verification compared every group count and sum. All four deployed code hashes, RevisionIds, full safe function configuration, concurrency caps and RDS configuration matched the initial baseline before and after every round. No application code/package/configuration, IAM, network, Secret or database instance change. Only separate local orchestration/offline verification/report tooling was added. All original timing/configuration evidence and historical resources/reports retained. Final tables contain the 10K result; no larger or further round was launched. No active request or local round lock remains. Custom timestamps are not SAAF; clock skew unmeasured, subsequent does not prove warm execution.

## LIVE RDS recovery, deployment, single1K and cleanup PASSED - 2026-11-27 UTC

This is the CURRENT live checkpoint and supersedes older not-deployed/not-tested/paused notes below, which remain as dated history. Evidence/report test-output/rds-helper-refresh-execution-20261127-01/FINAL_REPORT.md and execution-summary.json. Run run-20261127T045927Z-38590047de734cb89b6b18853c9c3db1.

Explicit admin/client identities verified. Authorized helper Description-only update succeeded, all other code/config/permissions unchanged; new RevisionIdcdb97ad7-0a01-4c30-8c1b-b508a479955d. ONE inspectExactRecovery passed all3 fixed Secret reads; first ONE resumeExactRecovery passed schema/users/SQL grants/verified TLS. No Secret created/overwritten/rotated/deleted in this execution and no old initialize/recover replay. Historical CloudTrail now directly shows all8 helper reads succeeded and session creation04:56:40Z after Query grant04:14:58Z, with actual application VersionId/AWSCURRENT fields. This validates the refreshed path without proving every earlier internal denial mechanism.

Deployed reviewed application ZIP9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a to existing Transform/Prepare/Load/Query; all CodeSha256 lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=. Updated only approved RDS database environment for Prepare/Load/Query; roles/URLs/network unchanged. Added exact own-Secret runtime permissions and3 permanent endpoint bindings; retained all old grants. Each changed application role was followed by approved code/config refresh before validation/invocation. Future role permission additions must include this refresh gate.

Exactly ONE real1K: Prepare1, batches200/200/200/200/198, serial client concurrency1, no Load retry. Full independent CSV/Decimal comparison PASSED998/14493.04 and ALL groups1/36/1. Raw timing13 records, samples Transform5/Load5/Query3, handoff5; no missing/invalid/negative samples. Processing ms Min/Max/Avg: Transform70.935/526.462/193.083; Load540.239/7044.785/2018.290; Query359.556/6301.374/2349.626. Handoff2452/3684/2723.8ms. Round preparation-start through final Query validation66227.369ms (includes readiness/auth/Prepare); Prepare HTTP start through final Query55902.955ms; Prepare server6180.878294ms, HTTP7759.323ms; post-Prepare TLQ48005.736ms. Helper bootstrap/deployment, batching and independent verification outside round boundaries. Preserve every original field and raw record.

Actual before/after configuration matched: all4 functions512MiB/java21/x86_64/timeout30s, reserved Prepare1/Load2/Query2, Transform unreserved; do not equate these caps to observed client concurrency. RDS mysql8.4.11/db.m7g.xlarge/SingleAZ/20GiB gp3/3000IOPS/125MiBps/default.mysql8.4 in-sync/private/encrypted/available. Global SQL mode NO_ENGINE_SUBSTITUTION; JDBC STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION; utf8mb4/utf8mb4_0900_ai_ci/UTC/TLS verified. Actual readbacks saved with run. Legacy joeSettingsMatched approval flag is NOT evidence of Joe actual deployment equivalence; settings-approval-scope records joeActualDeployedParametersVerified=false/formalBenchmark=false.

Ownership-scoped cleanup PASSED: deleted only temporary helper function/inline policy/role and exact2 temporary endpoint statements; explicit function ResourceNotFound/role NoSuchEntity confirmed. Preserve3 application Secrets/versions and runtime grants, original resources/endpoint/logs, helper log group7days, old Aurora (currently available; no start/modify action by this execution), all old reports/STOPs/rollback packages/shared ENIs. All4 business functions Active/Successful; no lock or request active. No new components, repeated/larger run, SAAF or timing table. This is ONE functional/timing probe, not a formal/repeated benchmark; startup/cache effects not separated, cross-environment clock skew unmeasured, handoff includes client/HTTP/scheduling and is not pure network/SQS wait. Old Aurora timings must not be relabeled RDS.

## Full Query request-chain audit found a missing execution-environment refresh step - 2026-11-27 UTC

READ-ONLY audit and local no-network diagnostics ONLY: no IAM/Secret/helper change, invocation, DDL, deployment, Prepare or data test. Complete result test-output/query-request-chain-20261127T043850Z/REQUEST_CHAIN.md and request-chain-summary.json. Fresh role/three resource policies/endpoint/KMS/helper artifact checked, not just simulation. All three actual requests have the same visible assumed-role ARN/principal/session creation04:14:46Z, account/Ohio/VPC endpoint/SDK/TLS/host; their actual resource ARNs match grants. Prepare/Load versions and AWSCURRENT directly match. Failed Query requestParameters is NULL and no additionalEventData supplies fields: its historical VersionId/Stage are UNKNOWN, not proven omitted. Current role policy equals phase B; no attached/boundary or Secret resource policies; endpoint helper principal/region/patterns cover all three. No visible field-based policy mismatch was proved.

Frozen deployed ZIP/hash/JAR bytecode confirm exact request setters; anonymous/no-network actual-SDK marshalling captured correct ARN/version/AWSCURRENT/host for each pin. Zero real credentials, values or network requests in that local test. This is NOT historical wire capture. Query CloudTrail canonical denial is no identity-based allow, request5c14712b-3574-4a65-8cd4-2ed3538baf59. Do not assert password mismatch, propagation delay or an invented missing grant.

Specific documented workflow gap: runtime session issued04:14:46Z, Query permission update submitted04:14:58Z, failure04:15:07Z; helper LastModified is still04:05:49Z. No helper update followed adding execution-role permission. AWS explicitly directs a trivial function code/config update after such permission additions to replace instances with outdated credentials (https://docs.aws.amazon.com/lambda/latest/dg/permissions-executionrole-update.html). Our orchestration omitted this step. This proves a workflow omission, not every internal historical authorization mechanism.

ONE unapplied repair proposal: admin-helper/helper-execution-refresh.REVIEW.json and helper-execution-refresh.request.REVIEW.json (under rds-mysql-alignment from deployment/) contain a Description-only update for existing helper with RevisionId guard. No IAM, role, code, environment/VPC/runtime/memory/timeout, Secret or business change. No rebuild required. After explicit approval, fresh-state checks, single update and Active/Successful/newRevision/config acceptance, perform ONE separately authorized read-only inspectExactRecovery and verify actual3 requests plus new visible session creation after grant. First resumeExactRecovery/DDL and reviewed downstream deployment/one1K/cleanup only after acceptance. Do not create Query, run old initialize/recover or clear existing STOP files. No further permission broadening proposed.

If needed, a no-value diagnostic plan allowlists request ARN/version/stage/region/host/attempt in readPinned and aborts before HTTP transport; no headers/credentials/response/body/debug/password hashes. It would require helper-code/invocation approval and has not been deployed. Only the offline equivalent ran. Persistent failure with matching fields should use the exact request evidence for AWS-side evaluation, not guessed grants. All current3 Secrets/temporary resources/old Aurora/packages/reports remain; zero RDS1K/timing samples, no cleanup or running request. Joe startTime clarification remains non-blocking.

## Query created and exact authorization complete; read-only Query verification STOPPED - 2026-11-27 UTC

User explicitly authorized the single DescribeSecret repair, a fresh absence check and one additional stageQuerySecret call, then the previously approved downstream flow. Verified both identities/account803964124311/Ohio, last handler writesMayHaveCommitted=false/ddl=false/no attempted Secrets, explicit current Query ResourceNotFound, original helper owner/hash/RevisionId and RDS target. Applied ONLY metadata suffix repair and readback matched. Reused existing Active helper; no code re-upload. ONE additional stageQuerySecret SUCCEEDED. Prepare/Load pinned credentials were read successfully inside helper memory, never output. Created Query ONCE, returned QUERY_CREATED_AWAITING_EXACT_AUTHORIZATION; no Query read or DDL in that stage.

Actual Query ARN arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/query-MpoX5t; version f7af9bdd-c283-319b-9cd2-14c914e040a6. Administrator metadata/version-list/owner/key checks passed. Generated phase-B policy from actual acknowledged response SHA2565fc5133edbcde6de12aee0716b61ff7af9c097813772c5de14e4b5e061f2182d; applied/read back three exact ARN/version/AWSCURRENT/Ohio read grants, removed ALL helper CreateSecret/TagResource rights. Correct pin simulations allowed; wrong/unrelated denied. No wildcard GetSecretValue grant, endpoint/KMS/business role or existing Secret change.

ONE inspectExactRecovery then STOPPED at EXACT_READ_PINNED_QUERY: AccessDeniedException request5c14712b-3574-4a65-8cd4-2ed3538baf59. CloudTrail event06536efa-d8ce-3ca9-980a-f455d1932d92 at04:15:07Z confirms GetSecretValue denied on exact Query ARN; AWS reason no identity-based policy allows the action. Prepare and Load pinned reads succeeded in that same inspection. Rejected event requestParameters are null; expected version/stage come from frozen event/source and metadata, not that denied event. Full actual inspection snapshot matched the approved fingerprint, TLSv1.3 VERIFY_IDENTITY and no target schema/accounts. No resumeExactRecovery was invoked; no DDL reached.

Stopped ALL writes and did only metadata/policy/role/endpoint/state/history reconciliation. All three Secrets exist with expected owners and sole pinned AWSCURRENT versions; Query has no resource policy. Current helper policy exactly equals generated phase B, no attached policies/boundary, no creation/tagging rights. Endpoint unchanged. RDS remains available with target configuration; helper remains Active/Successful at unchanged RevisionId0ed3476c-d39c-4913-9dda-5431717c68ae. The exact reason for historical authorization mismatch remains UNRESOLVED. Policy update request began04:14:58Z and inspection request04:15:05Z, but timing alone does not prove propagation. AWS documents IAM eventual consistency/cache effects and simulator/live differences; neither is evidence that this specific failure was propagation. Do not keep broadening or rewriting permissions, infer password mismatch, or equate simulation/readback with live acceptance.

NO business bindings/deployment, Prepare,1K, timing samples or cleanup. All old Aurora/permissions/packages/STOPs/reports, temporary helper/role/log/endpoint statements and the three application Secrets retained. No automatic retry, rollback, deletion, rotation, duplicate Query or lock removal; no request remains in flight. Do not rerun stageQuerySecret or the previous continuation controllers, which correctly expect Query absence. Any user-directed continuation must freeze the accepted three exact grants, preserve actual Query receipt/pins, recheck all metadata/current state, and explicitly authorize a new single READ-ONLY inspectExactRecovery acceptance check before first resumeExactRecovery/DDL. No new IAM privilege is proposed. Persistent denial should be investigated with exact request evidence, not data tests or broader permissions.

Execution test-output/rds-metadata-continuation-20261127-01 contains safe call intents/receipts, real creation checkpoint, phase-B policy/simulations, failed inspection and STOP. Reconciliation test-output/query-exact-read-reconciliation-20261127T041610Z; filtered exact failure history test-output/query-denial-history-20261127T041938Z. Initial empty history was not treated as no request; a later history-only read found the event without repeating the value read. Source docs https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot.html#troubleshoot_general_eventual-consistency and https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html . Joe current startTime clarification remains recorded and is not a blocker; no SAAF/table/large test added.

## Exact authorization/helper update accepted; absent-Query metadata check STOPPED - 2026-11-27 UTC

Admin/dev identities, target RDS available/configuration, helper ownership/RevisionId and approved ZIP/JAR hashes passed. Exact phase-A helper policy applied/read back and correct-pin simulations passed. One existing-helper code update accepted; Active/Successful/config verified, Base64 sHkUSACQbU1TLjsAM25UPitomiyg+MVP31+pYrcICZU=, RevisionId0ed3476c-d39c-4913-9dda-5431717c68ae. No endpoint/business-role change.

ONE stageQuerySecret stopped at EXACT_INSPECT_GUARDS BEFORE any Secret creation/application pinned-value read/DDL. SDK AccessDeniedException requestf67d2dea-05c3-4cda-aafa-dce6329a551e is corroborated by historical event25570a5d-2667-3436-b4b2-c146215df7e3: DescribeSecret denied on missing name tcss562-sync/rds-v1/query, reason no identity-based policy allows it. Prepare/Load DescribeSecret succeeded. Administrator Query read explicitly ResourceNotFoundException; existing two Secrets unchanged. The prepared phase-A metadata narrowing was incomplete for this absent-name guard. This is not another observed GetSecretValue failure, password mismatch, propagation conclusion or SAAF blocker. Initial empty history response was not treated as absence; later history identified the exact request. Multi-resource IAM simulation must be read via its individual ResourceSpecificResults, not its aggregate decision alone.

All writes stopped. No Query created, schema/account/table/grant DDL, business binding/deployment, Prepare,1K or cleanup; timing samples0. Master was read only inside authorized helper memory for the read-only JDBC inspection, never returned/logged. New helper and phase-A policy remain, all previous resources/Secrets/logs/packages/STOPs/reports retained; no automatic retry, rollback or lock removal. No request remains running. RDS remains available. Evidence test-output/rds-exact-execution-20261127-01/execution-summary.json, test-output/exact-stage-stop-reconciliation-20261127T040715Z and test-output/exact-metadata-scope-20261127T040815Z.

Unapplied metadata-only repair runtime-policy-exact-query-metadata.REVIEW.json SHA256e90f28f38047d3191af4fb4b9ff7d256140159f9cdd26406463c4fde98138159 adds ONLY query-?????? to the DescribeSecret metadata statement, retaining Ohio. Exact GetSecretValue ARNs/versions/AWSCURRENT, creation scope and all other statements unchanged; local delta test passes. This bounded metadata pattern is not a wildcard Secret-value grant. No new helper package/upload needed. Detailed review remains in admin-helper/secret-recovery.REVIEW.md. New scripts/continue_exact_metadata_recovery.py is prepared/compiled but NOT RUN: fresh evidence/current-state checks, one metadata repair, reuse deployed helper, then ONE ADDITIONAL stageQuerySecret invocation followed by the previously approved exact-Query/inspect/resume/deployment/one1K/cleanup gates. It never bypasses or deletes prior STOP. Applying this new permission and the additional stage invocation require explicit user continuation after the actual failure; no silent retry is implied.

Joe clarified current code uses startTime. Attribute initializationTime subtraction ONLY to commit98fa19f6891160155fa57fccaa1cfbedf714d2a3; do not apply it to current deployment. TIMING.md updated; no SAAF/table/component added and no measurement-alignment pause. The actual AWS metadata authorization failure is the sole current stop.

## Exact Secret authorization and staged recovery prepared; cloud paused - 2026-11-27 UTC

This turn performed ONLY authorized metadata/policy/event reads and local implementation/tests/build. No IAM/resource modification, helper upload/invocation, Secret-value read, DDL, business deployment, Prepare, data test or cleanup. Old STOP records/reports/resources remain untouched. Complete enumerable helper role policy audit: one inline policy, no attached/boundary, account explicitly not in Organizations, no Secret resource policies, unchanged endpoint and same AWS-managed KMS key/policy. Historical Prepare success and Load denial used the same session/region/endpoint; denied requestParameters are null. Current explicitly supplied tag contexts simulate allowed for both, not proof of historical service context or propagation delay. Evidence test-output/helper-effective-permissions-20261127T031228Z.

New unapplied phase-A policy runtime-policy-exact-existing.REVIEW.json (SHA2569a90bad5f59f36a75ee6e463725fa0c676dbb06e2e5f4d7805918a9a3375bb6c) replaces tag-conditioned reads with exact Prepare/Load ARNs AND pinned VersionId/AWSCURRENT/Ohio conditions; no wildcard Secret reads. Metadata scope narrowed; creation narrowed to missing Query only. Master/log/ENI constraints retained; endpoint/KMS/business roles unchanged. Access Analyzer no findings and6 read-only simulations passed (two correct grants, four denials). Query full exact policy/events can only be generated from its actual acknowledged creation receipt; template is not applicable. Phase-B removes all helper Secret creation/tagging permissions.

New stageQuerySecret creates only missing Query and returns ARN/version then ends without Query Describe/Get or DDL; administrator must verify metadata, add its exact read grant and read back the policy before inspectExactRecovery. Independent inspectExactRecovery then reads all pinned credentials only in helper memory without writes; resumeExactRecovery reuses all three persisted credentials and executes only unchanged guarded canonical schema/accounts/grants. No overwrite/rotation/deletion/replay. Exact recovery receipt lineage preserves all original failed initialize/recover records. Legacy controllers/operations are not the new execution path.

Final local package test-output/rds-admin-helper-exact-staged-20261127/package: ZIP b079144800906d4d532e3b00336e543e2b689a2ca0f8c54fdf5fa962b7080995; Base64 sHkUSACQbU1TLjsAM25UPitomiyg+MVP31+pYrcICZU=; JAR5205126958fcb1861dfdcfe6ec218308331168138033f18e9b4cdba754ace7e5. Java145/Python6 tests and packaged guard/JDBC/SDK smoke passed. Only production RdsAdminOnceHandler changed from prior helper; business package and custom timing unchanged. See existing admin-helper/secret-recovery.REVIEW.md for complete minimal policies and consolidated future steps. Await approval; real RDS1K and timing samples remain0.

Secondary SAAF reference audit completed for Joe pinned commit98fa19f6891160155fa57fccaa1cfbedf714d2a3, not verified5M deployment. Inspector constructor startTime is epoch-ms; runtime uses wall-clock difference at finish; endTime separately sampled then mapped to UTC DATETIME(3). Recorder calls finish BEFORE logging and metric DB connection/INSERT, so reported runtime excludes those metric persistence costs. Pinned Load latency uses static initializationTime minus per-message send timestamp, not invocation startTime; warm reuse/last-message overwrite prevents direct equivalence to our per-batch T2-T1. Our handler durations remain monotonic/custom, not SAAF. Detailed sources/units/boundaries in TIMING.md and test-output/joe-saaf-reference-98fa19f6891160155fa57fccaa1cfbedf714d2a3. Newly named attachments/5M reports were not readable in this session; actual deployment/schema/memory remains unverified. No SAAF/table or larger test added.

## Recovery helper deployed; recovery stopped on Load Secret read authorization - 2026-11-27 UTC

User authorized the reviewed recovery through a single1K and scoped cleanup. Exact admin and developer STS identities, RDS available target, helper role/owner/config/RevisionId, repaired policy/unchanged endpoint, final ZIP/JAR hashes, Prepare metadata/pinned version, missing Load/Query and unchanged four business functions all passed preflight. One helper UpdateFunctionCode accepted; Active/Successful and exact final Base64 hash vnrRmwtRXSOfPV1bry+zijr175syJw0MaurpmU4Jzso= verified. New RevisionId02c60e3b-fd07-40bd-9a5d-8869ef776284. Configuration/ownership remained matched; no role/endpoint recreation.

ONE recoveryInspect passed RECOVERY_READY: verified-identity TLSv1.3, approved RDS parameter/baseline fingerprint, no target schema/accounts, original Prepare ARN/version/owner and pinned in-memory credential read. ONE recover reused Prepare, acquired lock/rechecked guards, created only Load Secret, then STOPPED at RECOVERY_VERIFY_SECRET_LOAD. CompletedStages only SECRET:load; writesMayHaveCommitted=true, ddlMayHaveCommitted=false. No SQL schema/table/user/grant action reached; Query was not created. Original initialize was never replayed.

Read-only reconciliation: Load ARN arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/load-eGrJXH exists with sole AWSCURRENT version c7aa777b-d040-38f1-a776-1badf7a5b2c6, expected Project/InitializationId, no deletion. Prepare ARN/version unchanged. Query DescribeSecret explicitly ResourceNotFoundException. CloudTrail at02:59:56Z identifies Load GetSecretValue AccessDenied, request92b5a54f-5a0b-47ea-bc33-f217214b16b2, event232a2440-061a-389f-90b3-792b00e8daa4; reason no identity-based policy allows the action. DescribeSecret succeeded; pinned Prepare reads succeeded. This is retrieval authorization failure, before Load JSON/password comparison. Current repaired role and endpoint match review. Current correct tags do not establish historical authorization context; propagation versus other condition behavior remains unproven. Do not declare password mismatch or a proven propagation delay.

Stopped all writes immediately. No business/runtime role binding, endpoint update, four-function deployment, Prepare,1K or cleanup. RDS remains available with target configuration. Zero data/timing samples; no same-round configuration/timing report can be claimed. Helper/role/log/temporary endpoint statements and both application Secrets retained. No rollback, deletion, rotation, retry or lock removal. Execution completed; no request remains in flight. Old Aurora/packages/permissions/reports and original STOP are preserved.

Evidence: test-output/rds-recovery-execution-20261127T021500Z/execution-summary.json, safe per-call intents/receipts, helper acceptance, separate recovery responses and STOP; reconciliation test-output/rds-load-secret-reconciliation-20261127T030752Z includes metadata and filtered management events. Values were read only inside the authorized helper memory and never returned/logged/persisted to local evidence. Source receipt integration tests2 passed; original failed initialize response was not relabeled or overwritten.

Next continuation requires a reviewed path that recognizes BOTH existing Prepare and Load exact ARNs/versions, creates only missing Query, preserves all credentials and ownership, and separates new-Secret creation from later verified readback/DDL rather than assuming immediate tag-conditioned authorization. This is a proposal, not an applied repair or proven root-cause cure. First reconcile the read condition without initialize/recover probes; any new value-read checkpoint must be explicitly authorized. Current recover deliberately rejects existing Load and must not be replayed or have guards bypassed. Maintain paused state pending a user-directed diagnostic/recovery checkpoint.

## Helper IAM repair applied; independent recovery release ready for review - 2026-11-27 UTC

Authorized single-key repair completed using verified account803964124311/user/tcss562-admin in us-east-2. Exact role ID/tags, original policy and approved SHA checked; one PutRolePolicy accepted and readback matched. Only ReadOnlyThisAttemptAppSecrets tag key changed to aws:ResourceTag/InitializationId. No endpoint/business role update or Secret-value read. Evidence: test-output/helper-tag-repair-20261127T014025Z.

Independent recoveryInspect/recover operations implemented with fixed Prepare ARN/version/owner, approved baseline/TLS checks, lock and absence rechecks, pinned in-memory reads, reuse of existing Prepare credential, creation/readback of only missing Load/Query Secrets, unchanged canonical SQL and exact grants. Unexpected objects/version drift/uncertain requests stop without replay. Original initialize and STOP remain untouched. Distinct response fields identify reused versus created Secret ARNs.

Final release test-output/rds-admin-helper-recovery-final-20261127/package: ZIP SHA256 be7ad19b0b515d239f3d5d5baf2fb38a3af5ef9b32270d0c6aeae9994e09ceca; AWS Base64 vnrRmwtRXSOfPV1bry+zijr175syJw0MaurpmU4Jzso=; JAR SHA256 2f21431928cb02069eb6d7bc7e8f2b34f49f911e181063066c329337097065e6. Java138 tests and packaged pre-network/JDBC/SDK smoke passed; Python exporter3/independent verifier5 passed; local reference998/14493.04/all1-36-1 passed. Production source changed only RdsAdminOnceHandler relative to the preceding helper release. Old application deployment package and helper releases retained.

Cloud still runs previous helper code; recovery package NOT uploaded, no recovery invocation/SQL initialization/business deployment/Prepare/1K/cleanup. See admin-helper/secret-recovery.REVIEW.md (under rds-mysql-alignment from deployment/) for exact approval sequence. The old release controller still expects original initialize acceptance: do not reset STOP or manufacture initialize-response files. Separate recovery receipt integration must be reviewed before downstream operations. Await consolidated confirmation before cloud recovery.

Timing remains custom handler metadata plus timing.jsonl, NOT SAAF, no new timing table. File-only comparison exporter supports processing/handoff statistics, missing/negative counts and configuration evidence. Same-round actual memory/concurrency still needs before/after cloud readbacks at the authorized test checkpoint. Teammate5M files were not accessible; detailed SAAF boundary/memory assertions remain unverified. No larger run added; target remains one real RDS1K after accepted recovery.

## Read-only Prepare Secret diagnosis - 2026-11-27 UTC

Historical GetSecretValue for prepare-MiGVgc was denied because no identity-based policy allowed the action (request4ee38417-0b00-4ac6-ac94-0992797a4126), after successful DescribeSecret. Failure preceded parsing/password comparison. Secret owner tags and sole AWSCURRENT version ef9ad278-9898-36bb-8b7c-6bf91bf45470 confirmed; no value read. Live helper/endpoint policies match review. Controlled simulations isolate the app-read tag condition: original/exact ARN implicitDeny; global aws:ResourceTag key allowed. Historical condition mismatch mechanism remains unproven; original JSON passes syntax validation. Narrow replacement policy prepared, NOT APPLIED.

See rds-mysql-alignment/admin-helper/secret-recovery.REVIEW.md (from this directory; IMPLEMENTATION uses admin-helper/secret-recovery.REVIEW.md) for exact evidence, unapplied fix and guarded recovery design. Evidence: test-output/rds-secret-readback-diagnostic-20261127T003725Z and simulations-20261127T005935Z (full simulation directory prefix is rds-secret-readback-diagnostic-). Existing Secret/resources/reports preserved. No cloud mutation, helper invocation, reinitialization, deployment, Prepare, data test or cleanup. Original STOP remains. Recovery requires separate implementation/testing and authorization; original initialize must not be replayed.

## Resumed helper creation/real TLS passed; initialization stopped before DDL - 2026-11-27 UTC

User explicitly resumed approved phases, allowed connect/read timeout adjustments and read-only reconciliation on renewed connection uncertainty. Host read-only diagnosis found no environment/WinINet/WinHTTP proxy or CA/endpoint override; exact initial connection-close cause remains unknown. Reused exact existing role/log/endpoint, rechecked helper absence with explicit ResourceNotFound, then submitted ONE newly authorized CreateFunction with TLS verification retained, maxAttempts1, connect30/read300. It succeeded. Helper Active/Successful, Base64 CodeSha256 zsTkC18VBhnXw6FaZwKyw5oiCf5rVgyIxP9Ewf73FTo= (hex cec4e40b5f150619d7c3a15a6702b2c39a2209fe6b560c88c4ff44c1fef7153a), role/handler/Java21/x86/512MiB/120s/VPC/env/owner tags matched. Reserved concurrency1 accepted and verified. No original resource recreated.

Real inspect PASSED: JDBC VERIFY_IDENTITY/public CA and hostname checks, TLSv1.3 TLS_AES_256_GCM_SHA384; MySQL8.4.11/InnoDB, utf8mb4/utf8mb4_0900_ai_ci server/client/connection/tlq, UTC clocks; global SQL mode NO_ENGINE_SUBSTITUTION and JDBC session STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION. No NO_BACKSLASH_ESCAPES. Existing tlq present, isolated schema/accounts/appSecrets absent at inspect. Safe parameter snapshot/hash preserved, no global/session business parameter override by helper.

ONE initialize invocation returned STOPPED at VERIFY_SECRET_PERSISTED_PREPARE. It successfully created tcss562-sync/rds-v1/prepare-MiGVgc (ARN arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/prepare-MiGVgc), completedStages only SECRET:prepare, writesMayHaveCommitted=true, ddlMayHaveCommitted=false. NO CREATE DATABASE/TABLE/USER or GRANT reached. Load/query Secrets not attempted. Sanitized stage alone does not identify whether metadata/owner/read permission/retrieval/parse/value comparison failed; do not claim a confirmed credential mismatch or policy cause. Secret value was never returned/logged.

Stopped immediately per user rule: no retry/reinitialize/repair/rotation/rollback/cleanup or further cloud request after failure. Helper invoke API succeeded but handler acceptance failed. All four business functions and existing application roles/authorization unchanged; no Prepare or data round, zero timing samples and no correctness result. Retain temporary helper/role/log/endpoint grants plus newly created prepare Secret, all old Aurora/Secrets/packages/logs/reports. Current local round lock absent, none removed. Next step only read-only reconciliation of new Secret metadata/tags, helper/endpoint conditions and relevant key metadata under new direction; original initialize must not be repeated because owned attempt object now exists.

Evidence test-output/rds-resume-20261127T002052Z: host-network-review.json, fresh ownership/read checks, new function creation receipt, verified config/concurrency, inspect-response.json, initialize-response.json, full call intents/receipts, STOP.json, execution-summary.json and SHA256 manifest. Original failed execution and previous reconciliation preserved unchanged.

## Read-only reconciliation confirms helper absent; temporary resources intact - 2026-11-27 UTC

At user request, explicit tcss562-admin/us-east-2 STS again confirmed account803964124311 and exact user/tcss562-admin ARN. GetFunctionConfiguration for tcss562-sync-rds-admin-once returned an explicit ResourceNotFoundException (zero retries). Current helper absence is CONFIRMED, superseding prior UNKNOWN status; this does not reconstruct historical server handling. No function call or resource mutation occurred. Because absent, actual CodeSha256/Role/Handler/VPC/tags/State/LastUpdateStatus are unavailable, not mismatches. Expected ZIP CodeSha256 Base64 zsTkC18VBhnXw6FaZwKyw5oiCf5rVgyIxP9Ewf73FTo=, corresponding to hex cec4e40b5f150619d7c3a15a6702b2c39a2209fe6b560c88c4ff44c1fef7153a; local ZIP rehashed and matched.

Temporary role tcss562-sync-rds-admin-once-role exists, immutable RoleId AROA3WL767SL56FR4VELB matches creation receipt; Project/InitializationId tags, trust and RdsAdminOnceRuntime policy match review. Only that inline policy, no attached managed policy. Helper log group exists, owner tags match, retention7days/storedBytes0. Endpoint vpce-0af3bbbb027193da6 available/private DNS, exactly original2 plus reviewed temporary2 statements; original rules unchanged, no unexpected statements. New RDS available/mysql8.4.11/db.m7g.xlarge/20GiB gp3/3000IOPS/125MiBps/SingleAZ/private/encrypted, expected endpoint3306, parameter group default.mysql8.4 in-sync, no pending modifications.

Full safe responses/original ResourceNotFound error/comparisons/receipts/hashes: test-output/rds-helper-reconciliation-20261127T001809Z/reconciliation-summary.json. Original failed execution STOP/partial creation ledger left untouched. No recreate, IAM change, concurrency change, invocation, initialization, business deployment, data test or cleanup. Continuing plan requires a new user-directed checkpoint: do not rerun the whole provision phase (it would recreate owned role/log/endpoint). Investigate upload connection locally/read-only as needed without speculative CreateFunction probes; after explicit resume approval and renewed exact absence checks, submit only one new function creation using existing verified role/log/endpoint, reconcile Active/hash/config/tags, then set planned concurrency1 and continue inspect-to-single1K within the approved scope. Any new failure/uncertainty stops again. Old Aurora/permissions/packages/logs/reports and all temporary artifacts remain preserved.

## Authorized RDS execution stopped on ambiguous CreateFunction - 2026-11-27 UTC

Explicit user authorization covered phases1-7 under admin tcss562-admin and client tcss562-dev, Ohio, fail-stop/no retries. Both exact account803964124311 identities verified. Local execution audit corrected nullable character_set_results handling in read-only helper inspection (no IAM/SQL scope change);128Java tests passed and old helper package preserved. Revised helper ZIP SHA256 cec4e40b5f150619d7c3a15a6702b2c39a2209fe6b560c88c4ff44c1fef7153a, JAR eac02f9151ef7197046ff5b02171f462383263c8170330a5e7c1a671d88eb7c3. Existing application artifacts unchanged. CLI success metadata strips RequestId, so creation receipts use actual response SHA and service RoleId/RevisionId rather than fabricated IDs; cleanup planner retains live-ownership checks and local tests pass.

Preflight PASSED: new RDS exact configuration, both identities, helper function/role/appSecret absence, no round lock, all four existing functions/code/config/rollback-byte snapshots, endpoint before-image. Created only temporary role tcss562-sync-rds-admin-once-role and RdsAdminOnceRuntime inline policy (read-back confirmed), new helper log group with7day retention, and two reviewed temporary endpoint statements (all original rules preserved, read-back confirmed). Then ONE lambda CreateFunction upload for tcss562-sync-rds-admin-once failed: connection closed before receiving valid response from regional /2015-03-31/functions endpoint. AWS_MAX_ATTEMPTS=1. Function may have been accepted; existence/state UNKNOWN. No retry or further AWS action after this failure.

Evidence: test-output/rds-execution-20261127T001202Z, full CLI stderr/stdout, per-call write intents/receipts, incomplete creation ledger, STOP.json and execution-summary.json. Creation did not reach concurrency/active/ownership acceptance. DO NOT mark helper absent/present or repeat CreateFunction. No inspect/initialize/verify invocation, new application Secret/account/table, business Lambda update, Prepare or1K started. Correctness and timing NOT_RUN (zero samples, not a timing validation result). No automatic rollback/cleanup/lock removal. Temporary role/log group/endpoint authorizations remain deliberately retained. All old Aurora/Secrets/authorization/code/packages/reports retained.

Next action after user-directed resume is READ-ONLY reconciliation of exact helper function ARN/state/hash/RevisionId/tags and role/endpoint ownership, then decide continuation from accepted state. No duplicate creation, data retry or Prepare is implied. Current execution remains STOPPED; do not bypass its persisted STOP/phase markers.

## Temporary RDS administrator helper built; cloud actions unexecuted - 2026-11-26

Completed code/local validation/offline packaging only; no readiness re-investigation or AWS resource API call, Secret-value read, initialization, deployment, real Prepare or cloud test. RdsAdminOnceHandler implements strict read-only inspect, approved-fingerprint/lock/name-absence guarded initialize, and owned-account/grant/TLS verify. Passwords remain memory-only; Secrets are persisted/read-back before accounts; no automatic retry/resume/reset/deletion or atomic-rollback claim. Failures retain safe stages/ARNs/attempt evidence and block repeat initialization. Actual SQL audit confirms Prepare CREATE/DROP both tables, Load SELECT/INSERT payments only (no tracking SQL), Query SELECT payments only; canonical SQL/business rules/indexes200serial/custom timing unchanged.

127 Java/37 Python tests passed; source CSV/Decimal reference998/14493.04/all1-36-1 groups passed; RDS-envelope group corruption tests and cleanup ownership tests passed. Packaged JDBC/guard smoke passed. Real IAM/TLS/DDL remains untested. Existing application binaries/runtime sources unchanged. Helper evidence/source snapshot/review JSON/JUnit/provenance under test-output/rds-admin-helper-local-20261126; exact config/policy/events under rds-mysql-alignment/admin-helper. Helper JAR SHA256 a2bb9def13bf1d14a9d682ff6843293a9e0043d6cb8daf8b5ca40ac205285046; helper ZIP SHA256 0dc1199c6b932e546542a8ce6cbdbdcbef0d4b16d5944ec0913cdf95d108cc4c, CodeSha256 DcEZnGuTLlRlQqjObL29y+8NSxbVlE7AkTzfldEIzEw=. Public truststore unchanged. InitializationId 0491946a-c634-4582-beea-20abdbbe6299.

Existing IMPLEMENTATION updated with complete packaged execution/permission/cleanup scope for ONE consolidated confirmation. New cleanup planner emits review only and rejects old/unowned/PENDING receipts; live ownership still mandatory before future writes. Preserve original tcss562-sync-init/Aurora/Secrets/roles/network/reports and all locks. No cloud action authorized by this local preparation; no root/default identity, new key or developer permission change. Older helper-not-built notes are historical and superseded.

## Verified non-root administrator readiness completed - 2026-11-26 23:16 UTC

STS and collector confirmed tcss562-admin -> account803964124311/user/tcss562-admin; explicit Ohio, no root/default fallback. Full readonly collection/evidence: test-output/rds-admin-collection-20261126T231627864148Z, safe metadata/original stderr/receipts/SHA256/conclusions. No EC2 running/stopped targetVPC, no SSM nodes/ECS clusters; Cloud9 unavailable to account. Existing Aurora-specific tcss562-sync-init does exist but is not an approved compatible RDS runner; preserve it and unrelated functions. No reusable approved entry identified. New prepare/load/query app Secrets confirmed absent (ResourceNotFound), superseding earlier permission gap. Runtime exact inline policies only read old own Secrets, with ENI/log guards to retain. Existing endpoint lacks new bindings/bootstrap CreateSecret; master KMS key is AWS-managed, no new KMS key/policy proposed. RDS target unchanged, actual JDBC/TLS/SQL still not checked.

Existing IMPLEMENTATION now holds concrete consolidated temporary helper -> inspect-only -> isolated schema/accounts/Secrets/grants -> exact runtime/endpoint additions -> four code/three admin config updates -> ONE locked1K -> temporary-access cleanup and rollback contingency. Helper package is not yet implemented/built, no deployable helper claimed. Joe UUID source issue remains closed; keep validated indexes for functional probe/disclose formal-comparison differences. No AWS write, credential-value read, deployment, initialization, SQL, invocation, Prepare or data test. User tlq-dev/default/tcss562-dev unchanged. Await consolidated review of new-resource/change scope; no small-step permission probing.

## Administrator profile resolves to tlq-dev; readiness stopped - 2026-11-26

User reported administrator login complete. Explicit host STS --profile tcss562-admin --region us-east-2 returned expected account803964124311 but ARN arn:aws:iam::803964124311:user/tlq-dev, the same previously limited developer identity. This confirms login/profile existence, not separate administrator authority. No claim of current effective administrator permission is made. The collector's tlq-dev rejection was retained and collection did not run; no denied operations were repeated or identity gate weakened. Safe identity/stop receipts under test-output/admin-session-identification-20261126. Need identify intended non-root administrator Console principal (or separately verify any explicitly approved change to tlq-dev authority) before admin readiness. No profile rewrite/login/cache/credential inspection, resource modification, initialization, deployment, SQL, Prepare or data test occurred.

## Administrator CLI login handoff; default checked explicitly - 2026-11-26

At explicit user request only, host STS with --profile default --region us-east-2 failed with session expired; no identity was returned. This is not proof default is or is not administrator. No default refresh/fallback/mutation occurred. Safe error receipt: test-output/admin-session-identification-20261126. Local aws login help and official CLI documentation confirm browser Console sign-in can create a separate named temporary login profile. Next user action: aws login --profile tcss562-admin --region us-east-2, selecting the existing intended non-root administrator Console session. Existing default/tcss562-dev must not be overwritten; no long-lived keys, auth URLs/codes/cache/credential exports collected. After interactive user login, verify actual account/ARN and use explicit tcss562-admin for the prepared read-only readiness collector. It has not run as administrator yet. No resource/permission change, database initialization, deployment, Prepare or data test occurred. Existing-entry absence remains unproven; use the already prepared temporary helper plan only if collection confirms no approved reusable path.

## Joe pinned source reviewed; administrator collection automated - 2026-11-26

Inspected Joe commit 98fa19f6891160155fa57fccaa1cfbedf714d2a3 via GitHub connector; eight saved source files match Git blob SHA. UUID source uncertainty is CLOSED: SQS random UUID per input occurrence, same carried UUID upserted by Load; S3 payments use plain INSERT/no UUID. Each Dispatcher invocation drops named business/tracking tables. Standalone SQL has state/hospital indexes, both runtime LoadRepository DDLs omit them. No Joe deployment/hash/live-index inference. Keep synchronous original duplicates/serial200/no retry and validated indexes for proposed functional1K; formal comparison should align actual runtime grouping indexes separately. No runtime/schema/package change. See JOE_DDL_COMPARISON.md and existing IMPLEMENTATION.md updates; old UUID-unknown gate is superseded.

Administrator resource collection now uses scripts/collect_rds_admin_readiness.py from PowerShell, explicitly confirmed existing admin profile/ARN, no manual ID hunting. Host profile names only default/tcss562-dev were listed; neither was selected as administrator. No admin identity or existing carrier is yet established, so cannot claim no reusable carrier exists. No long-term keys, login/profile overwrite or privilege expansion. Local self-check/doubles passed; initial PowerShell prototype was replaced because local script execution was disabled, without changing execution policy. Temporary dedicated VPC helper proposal, exact resource/action scope/cost/cleanup and consolidated initialization-through-single1K plan added to existing IMPLEMENTATION; not implemented/deployed/applied. Public AWS price pages checked; OpenCLI unavailable, official pages used directly. No AWS write/SQL/Prepare/data test.

## Unified RDS readiness stage completed; consolidated approval blocked - 2026-11-26

Current permitted read-only/local work is consolidated in rds-mysql-alignment/IMPLEMENTATION.md, not a duplicate plan. Evidence test-output/rds-stage-readiness-20261126T224317Z captures all four current code/Revision/role/allowlisted DB configurations and AWS_IAM BUFFERED URLs, existing Secrets endpoint policy and full DescribeSecret denials. Four functions still use old deployed code (three DB functions point to Aurora v2), no RDS cutover. Four hashes match existing rollback ZIP bytes. Immutable candidate hashes valid; runtime sources unchanged, no rebuild needed. Seven local RDS-profile doubles passed; no real Prepare.

Hard gates: no existing approved VPC administrator carrier established (EC2/SSM/init reads denied and not retried); tlq exists only as DBName metadata versus fixed application tcss562_sync_rds_v1; JDBC VERIFY_IDENTITY/actual SQL metadata unverified; Joe UUID/INSERT/index questions unanswered; three new Secret existence/role access unknown due to denied metadata reads; endpoint lacks new Secret-role and rds!db master pair. No defaults or unresolved evidence were fabricated. Existing SQL inspection now checks both schema names without DDL. Plan requests one consolidated action approval after carrier/schema/semantic/resource details are bound, preserving option A admin-owned config changes. No AWS writes, business tables, initialization, deployment or data round occurred. Local lock absent at inspection, must recheck. Old Aurora/resources/packages/reports retained; no automatic retry/rollback/cleanup.

## New RDS available; live network metadata accepted - 2026-11-26 22:40 UTC

Read-only host AWS calls explicitly used tcss562-dev/us-east-2 after STS confirmed account 803964124311 and exact tlq-dev ARN. tcss562-sync-rds-mysql is available, mysql 8.4.11, db.m7g.xlarge, Single-AZ in us-east-2b, encrypted/private, 20 GiB gp3/3000 IOPS/125 MiB/s, no pending modifications. Endpoint tcss562-sync-rds-mysql.cj6ke4cew4eg.us-east-2.rds.amazonaws.com:3306. Parameter group default.mysql8.4 is in-sync; actual effective SQL/session values remain unverified.

Subnet group tcss562-sync-db-subnets is Complete in vpc-064db30f86f55ef36 with Active subnet-0e2f2a32aa80c0f5f (2a) and subnet-0bc4a5d74fc15d7c9 (2b). Dedicated DB SG tcss562-sync-rds-mysql-db-sg / sg-0b5a087c23914d72e is attached and active. All three Prepare/Load/Query actually attach application SG sg-0eb53de41b6e5211c in the same VPC/subnets. Live SG metadata confirms application TCP3306 egress to NEW DB SG and new DB TCP3306 ingress from application SG are both saved. Old Aurora egress and Secrets443 remain. New DB SG retains all-protocol IPv4 outbound0.0.0.0/0; recorded, not modified, and not needed merely for established MySQL response traffic. No public CIDR DB ingress exists in returned rules.

Evidence: test-output/rds-readonly-acceptance-20261126T224000Z, raw responses/full stderr per call, safe summary, receipts and SHA256 manifest. All calls succeeded. This proves control-plane metadata/rules, not route/NACL/DNS reachability, JDBC/TLS, SQL correctness or performance. No resource/IAM update, deployment, initialization, SQL, Prepare or data test occurred. Historical package/schema remains unchanged; Joe UUID/index and effective business-parameter questions remain pending. Runtime rollout remains paused.

## RDS submitted by user; existing CLI profile verified - 2026-11-26

User reports new RDS was submitted in Console and is Creating; not yet live queried or accepted as available. Do not submit creation again. Local AWS profile issue is resolved: sandbox hid host .aws, while approved read-only host check found existing tcss562-dev login-session config and STS confirmed account 803964124311 / arn:aws:iam::803964124311:user/tlq-dev. No new credential, login, identity switch or config edit occurred; no credential/cache contents were inspected. Always specify region us-east-2 (profile has no default region) and profile tcss562-dev in the host-capable environment. Do not copy authentication material into the project. See rds-mysql-alignment/LOCAL_AWS_PROFILE_DIAGNOSIS.md and safe JSON receipt.

Agent performed no RDS query/write, Lambda deployment, initialization/SQL, Prepare or data test. A policy application remains user-reported, not fetched from IAM. Database availability, actual network/settings and UUID/index equivalence remain pending; no deployment/data workflow is authorized by resolving CLI visibility. Existing old resources/packages/reports retained.

## RDS network evidence reviewed; live verification blocked - 2026-11-26

See rds-mysql-alignment/NETWORK_SELECTION_REVIEW.md. Candidate reuse: tcss562-sync-db-subnets in vpc-064db30f86f55ef36, two recorded 2a/2b subnets. Saved Nov-26 Load/Query VpcConfig confirms application SG sg-0eb53de41b6e5211c; current Prepare SG remains unverified. New dedicated SG proposed name tcss562-sync-rds-mysql-db-sg has no verified existence/ID. Inbound3306 from actual Lambda SG must be paired with application outbound3306 to NEW DB SG; historical application egress only targets old Aurora DB SG, which must be preserved. Explicit-profile STS failed because tcss562-dev is absent locally; no live AWS inventory or writes occurred. No creation/deployment/Prepare/test; rollout remains paused.

## Option A applied by user; live verification unavailable - 2026-11-26

User reports option A applied. Application is USER_REPORTED, not independently verified: the agent attempted only `aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --output json`; local CLI failed with `The config profile (tcss562-dev) could not be found` before identity verification. No default/administrator/root fallback, credential-file inspection, IAM read, permission probe or cloud write followed. Do not claim current policy bytes or successful deployment authorization verified. Ask the user to read back the saved inline policy in Console and compare with option A. Original denial history remains preserved.

The next user-guided task is new RDS creation preparation in the existing administrator Console. Do not deploy Lambda, call Prepare or run data tests. Creation submission must await review of concrete settings and unresolved business-semantic choices; never substitute engine/class/storage or copy Aurora identifiers. Keep 8.4.11/db.m7g.xlarge/Single-AZ/20 GiB gp3/3000 IOPS/125 MiB/s, private TLS, independently managed credentials, old-resource preservation and paused data workflow. No AWS resource was created or modified by the agent in this turn.

## Preferred Lambda permission option A; unapplied - 2026-11-26

User prefers A: only missing code/read delegation; existing administrator handles future database-function configuration changes. Separate A/B review JSON files are saved under rds-mysql-alignment; original delta JSON remains unchanged and equals B, not A. A does not revoke existing VPC-conditioned Load/Query configuration grants. See LAMBDA_PERMISSION_REVIEW.md. No AWS/IAM application, resource creation, deployment or test occurred; pause retained.

## Lambda permission investigation closed; repair pending review - 2026-11-26

User supplied all seven tlq-dev policy documents, confirmed no groups or permissions boundary, and reported Organizations shows Create an organization/account not a member; no SCP applies on that reported status. No fresh agent AWS query occurred. Current identity policies lack Ohio Transform UpdateFunctionCode Allow, establishing a current missing-authorization cause; the original historical AWS error remains unavailable. Investigation is closed, but no permission repair is applied or deployment success claimed.

[Administrator review packet](rds-mysql-alignment/LAMBDA_PERMISSION_REVIEW.md) and `lambda-rds-permission-delta.REVIEW.json` propose only missing Transform/Prepare code updates, Prepare readiness reads, three DB-function configuration updates, and exact new-instance DescribeDBInstances. Load/Query code rights already exist. Configuration grants need explicit administrator approval because IAM cannot limit them to environment keys; existing VPC-conditioned grants are retained, not weakened. Exact own-Secret execution-role/endpoint/key changes are deferred until resources exist. No developer infrastructure/IAM administration is added. Administrator-performed rollout can avoid new developer grants.

No IAM application, AWS call, RDS creation, SQL/business-schema change, deployment or test occurred. Runtime packages and old resources/reports remain preserved. Rollout remains paused for approval and database/UUID/index prerequisites. Earlier notes calling the permission cause entirely unknown are superseded for CURRENT supplied policies only, not the lost historical AWS response.

## Joe DDL comparison saved; verified schema retained - 2026-11-26

LOCAL STATIC COMPARISON ONLY. [DDL comparison](rds-mysql-alignment/JOE_DDL_COMPARISON.md) and reference SQL/per-column JSON preserve Joe's supplied payments_raw definition (reference whitespace/keyword case normalized). Local canonical round SQL has 79 columns; Joe has 80. All 79 shared column declarations agree; Joe adds record_uuid CHAR(36) NOT NULL and a table-wide unique constraint, while omitting our two nonunique state/hospital indexes. Our current 77-parameter round INSERT does not supply UUID. UUID generation/write/conflict/reset policy was not supplied, so source-duplicate preservation cannot be established. No verified schema or loader was changed.

Joe reported utf8mb4_0900_ai_ci; this is declared teammate information with unverified scope. The DDL has no ENGINE/charset/collation clauses. Actual table engine, effective schema/table/column/connection settings and global/JDBC SQL mode remain unobserved; SQL mode is not inferred. Index/UUID overhead and potentially different query plans must be disclosed before performance comparison. No SQL, AWS, deployment, build or runtime test occurred. Existing artifacts/resources/reports remain preserved, rollout remains paused and Lambda deployment permissions remain unresolved.

## Joe JDBC template recorded - 2026-11-26

User-provided template (declared configuration, not observed runtime evidence):

```text
jdbc:mysql://%s:%d/%s?useSSL=true&requireSSL=true&serverTimezone=UTC&rewriteBatchedStatements=true
```

Explicit template properties: `useSSL=true`, `requireSSL=true`, `serverTimezone=UTC`, `rewriteBatchedStatements=true`. Host, port and database remain formatting placeholders. No Connector/J version or effective runtime metadata was supplied. The UTC property does not establish actual server/global/session time-zone values; the batch rewrite option does not prove a particular execution shape or measured performance.

Connection/server/database/table/column charset and collation, and global/actual JDBC-session SQL mode remain unverified and pending. No approval flag or observed setting is filled from this template. The template alone does not establish certificate-chain or hostname verification. Our existing VERIFY_IDENTITY, independently validated CA trust and hostname verification remain required; do not replace them with these legacy flags merely to copy Joe's URL. No shared passwords, credentials or certificates are required.

Documentation only: no source/configuration runtime change, rebuild, AWS call, IAM change, connection, SQL, Prepare, deployment or test. Existing packages remain unchanged; Lambda permission denial and rollout pause remain unresolved.

## RDS creation checklist and confirmed storage - 2026-11-26

DOCUMENTATION ONLY; CLOUD ROLLOUT REMAINS PAUSED. No AWS or pricing query, resource/IAM change, deployment, build, SQL/Prepare or test was performed in this update. Existing runtime code, immutable packages, historical reports, old Aurora and Secrets are preserved.

Joe confirmed 20 GiB gp3 with included 3000 IOPS / 125 MiB/s and no extra performance purchase. This storage decision is CLOSED, not pending teammate confirmation. The agreed target remains MySQL Community 8.4.11, db.m7g.xlarge, Single-AZ, us-east-2. Future newly created instance metadata checks are local deployment acceptance only.

[Creation checklist](rds-mysql-alignment/CREATION_CHECKLIST.md) now gives concrete resources, minimum permission responsibilities, saved-price cost basis and administrator Lambda permission steps. Parameters are split into (1) explicit business-result semantics: charset/collation, relevant global/JDBC SQL modes and canonical InnoDB/DDL/transaction rules; (2) defaults acceptable with actual configuration recorded, including time zones under the current string-date/aggregate contract and performance/operational settings; (3) independently secure connection settings. Passwords, credential material, certificates, Secret/network/account identifiers need not and must not be shared or required to match Joe. Material default-setting differences must still be disclosed before formal performance comparison.

Saved Ohio catalog baseline: $0.337/hour compute plus approximately $2.30/month for 20 GiB gp3; illustrative 730-hour compute+storage is $248.31/month. Secrets, retained Aurora, backup/log/network/Lambda and other usage charges are additional; no fresh quote was obtained.

Administrator review-only policy: `rds-mysql-alignment/lambda-operator-policy.REVIEW.json`, scoped to four exact Ohio functions for code/metadata and only Prepare/Load/Query for configuration writes. Prefer existing authorized administrator operations rather than expanding developer infrastructure/IAM rights. Inspect effective policies/boundaries/organization controls first; only generic ACCESS_DENIED survives from the earlier Transform update, so its exact denying policy/reason is unknown and the issue remains unresolved. No permission probe or policy application occurred. Preserve other environment keys and use guarded RevisionIds in any later authorized rollout.

IMPLEMENTATION, README, GP3_STORAGE_REVIEW, target/validation review JSON and machine-readable parameter classification now reflect these categories and closed storage agreement. Earlier entries below are historical: their broad `joePending` lists and storage-reconfirmation requests are superseded by this entry. Pre-edit planning copies are under `test-output/rds-next-step-planning-20261126`; immutable built-package snapshots are intentionally not rewritten. Outstanding work is business-semantic evidence, local resource/security/default selections, administrator resolution, separately authorized resource creation/deployment and one 1K validation. Custom handler timing remains NOT SAAF; clock skew remains unmeasured. No new RDS performance result exists.

## RDS gp3 local implementation built and validated - 2026-11-26

LOCAL IMPLEMENTATION COMPLETE; NO CLOUD CHANGE OR TEST. Joe agreed to RDS MySQL Community 8.4.11, db.m7g.xlarge, Single-AZ, 20 GiB gp3, included 3000 IOPS / 125 MiB/s, us-east-2. The explicit opt-in `rds-mysql-v1` runtime/client/verification path is now implemented. Default Aurora/local paths remain compatible; original business SQL, duplicate retention, 200-row serial batches, fail-stop/no-retry and custom handler timing are preserved. The old Aurora timings remain historical only, never a new RDS result.

Implemented: strict new endpoint/schema/role/own-Secret/TLS guards, effective RDS account/catalog/version and incompatible-session-mode checks before application SQL; isolated two-table RDS Prepare and matching acknowledgement; locked RDS client entry and fresh read-only all-four-function/instance/URL gate BEFORE Prepare HTTP; safe target/settings/readiness snapshots; RDS provenance verification and recomputed signed timing statistics. Mixed Aurora Prepare, wrong hardware/storage/performance, unknown settings, wrong code/URL/Secret/role or absent target metadata stop before a destructive request. No unknown SQL mode/time-zone/collation setting is silently rewritten.

Validation passed: 114 Java tests, 34 Python tests (15 client, 7 cloud-path doubles, 5 independent verifier, 7 RDS profile), packaged-JAR synthetic handler smoke, Python/Bash syntax and diff checks. Tests use HTTP/JDBC/AWS/preparation doubles and independent source CSV/Decimal reference work, not real RDS or real Prepare. Offline Maven package succeeded; no dependency upgrade or AWS/network request was made by the local implementation. Real RDS engine/TLS/collation/IAM/performance compatibility remains unverified.

New immutable artifact directory: `test-output/rds-adapted-local-20261126/package`.

- JAR `client-sync-tlq-rds-gp3.jar`, SHA-256 `0cf418ac31ebb90b1f4031e5889174499410445cdb8210bf9c93633e061f6bed`.
- ZIP `lambda-rds-gp3.zip`, SHA-256 `9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a`, CodeSha256 `lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=`.
- Manifest/provenance/source snapshots and `test-output/rds-adapted-local-20261126/validation.json`/logs preserve local evidence. Earlier Aurora, timing-only and preliminary local artifacts remain intact.

[Implementation and concrete future operation packet](rds-mysql-alignment/IMPLEMENTATION.md) contains resource/account/Secret/network/permission preparation, four-function code/configuration deployment, single 1K command, independent verification and matched old code+configuration rollback. New target/settings templates deliberately contain unresolved values/PENDING approvals and reject execution. Hardware agreement is recorded; charset/collation, global/JDBC SQL mode, global/session/system time zone, lower_case_table_names, parameter overrides/engine defaults, memory/redo/flush/binlog/isolation/packet, authentication/TLS/CA and operational settings remain separately listed in `target.review.json: joePending`. Prior default-parameter read denial and Transform code-update denial remain unresolved; no update or IAM probe was attempted.

No AWS call/resource creation/modification/start, deployment, real SQL/Prepare/database connection, cloud round, automatic retry/rollback, existing-lock deletion, commit or push occurred. Future gates: approved actual parameter evidence, newly authorized RDS/accounts/Secrets/network/CA identifiers, administrator permission resolution (including Prepare/Load/Query configuration and all-four read rights), explicit deployment and one 1K authorization. No 10K/100K or repeated benchmark is authorized. Timing remains custom handler timestamps, NOT SAAF; cross-execution-environment clock error remains unmeasured.

## RDS storage target changed to gp3; pause retained - 2026-11-26

LOCAL UPDATE / READ-ONLY ONLY. Latest user/teammate direction replaces the earlier gp2 target with gp3 while preserving RDS MySQL Community 8.4.11, db.m7g.xlarge, Single-AZ and us-east-2. The LOCAL capacity target remains 20 GiB. Joe's actual allocation, IOPS and throughput are not confirmed and remain null/pending rather than copied from the local proposal.

Fresh exact `tcss562-dev` / account `803964124311` / `arn:aws:iam::803964124311:user/tlq-dev` identity verification preceded the Ohio RDS orderability read. The exact mysql 8.4.11/m7g.xlarge gp3 option returned minimum 20 GiB, so the requested 20 GiB is supported WITHOUT increasing it. AWS RDS documentation specifies 20?399 GiB MySQL gp3 includes 3000 IOPS and 125 MiB/s, with no additional-performance provisioning in this tier. The API's overall 64000 IOPS/4000 MiB/s maxima must not be applied to 20 GiB; no move to 400 GiB is authorized.

Public Ohio MySQL Single-AZ gp3 rate is $0.115/GB-month, approximately $2.30/month for 20 GiB, including the baseline. Compute remains $0.337/hour; illustrative 730-hour compute+storage remains $248.31/month, excluding retained Aurora/other costs. Eligible extra-performance rates are $0.02 per additional IOPS-month and $0.08 per additional MiB/s-month; neither is added to this 20 GiB baseline estimate. Publication, SKUs and rate records are preserved.

[Current gp3 storage review](rds-mysql-alignment/GP3_STORAGE_REVIEW.md) and the main preparation README/profile/validation plan are updated. Joe must confirm actual StorageType, AllocatedStorage GiB, effective IOPS, throughput MiB/s, autoscaling maximum and pending/transitional storage changes. If his allocation/performance differs, report the mismatch and seek agreement rather than enlarging the local target. All other pending charset/collation/SQL mode/time-zone/parameter settings remain unresolved. Prior gp2 preparation versions are preserved in the new evidence archive and historical notes remain unchanged.

Evidence: `test-output/rds-gp3-readonly-20261126T192512Z-a0a08eef`, including identity/options, availability result, public price extraction and local checks. No resource creation/modification/start, capacity increase, IAM change, deployment, SQL/Prepare/test/benchmark, retry/rollback, lock deletion, commit or push occurred. Runtime code, canonical SQL, old Aurora/Secrets/packages/reports and custom handler timing are unchanged. The Lambda code-update denial remains unresolved. No SAAF integration or new RDS performance result is claimed; rollout remains PAUSED.

## Joe RDS MySQL alignment prepared locally - 2026-11-26

LOCAL PREPARATION / READ-ONLY VERIFICATION ONLY; rollout remains PAUSED. The requested target is a SEPARATE RDS MySQL Community 8.4.11 instance, db.m7g.xlarge (4 vCPU/16 GiB), Single-AZ, 20 GiB gp2, us-east-2. This is not an in-place Aurora engine/class change. Old Aurora, Secrets, packages, rollback copies and historical reports remain preserved.

Exact `tcss562-dev` / account `803964124311` / `arn:aws:iam::803964124311:user/tlq-dev` identity was verified before RDS reads. Ohio returned engine mysql 8.4.11, parameter family mysql8.4, and the exact m7g.xlarge/gp2 option with capacity range containing 20 GiB and VPC/encryption/AZ support. MultiAZCapable indicates optional support, not a Multi-AZ requirement; future configuration must explicitly select Single-AZ. Engine-default parameter metadata access was denied (ACCESS_DENIED), with no permission expansion/retry. No Joe SQL/parameter-group metadata was provided or queried; charset, database/table/column collations, global/JDBC session SQL mode/time zone and parameter overrides remain PENDING, not assumed equal to Aurora, local MySQL or catalog defaults.

Prepared files and concrete plans are under [rds-mysql-alignment](rds-mysql-alignment/README.md): target/profile JSON, untouched canonical business SQL copy, proposed isolated database placeholder DDL and qualified two-table DDL, minimum runtime grants, SELECT/SHOW-only environment/schema/TLS inspection SQL, Lambda configuration review and validation plan. Local structural checks passed, existing timing package/frozen source hashes remain unchanged. No SQL or cloud data test was executed. Runtime migration is NOT implemented and no new RDS-ready deployment artifact was built: current target guards deliberately still protect Aurora/local targets. Required guard/client/Prepare/reference-verifier adaptations are enumerated; unresolved endpoint/schema/Secret/account settings block cutover.

Important scope change versus the Aurora-only timing rollout: RDS needs Prepare code/config adaptation as well as Load/Query endpoint/schema/Secret configuration. Before any future Prepare, read-only metadata must verify ALL database handlers point to the approved new RDS target; checking the response afterwards would be too late to prevent an old Aurora reset. Preserve 200-row serial batches, source duplicates, canonical business SQL and custom handler timing/no retries. No SAAF is integrated; clock skew remains unmeasured. Old Aurora durations are historical Aurora observations, NEVER new RDS performance results.

AWS public Ohio MySQL Single-AZ prices: m7g.xlarge $0.337/hour, gp2 $0.115/GB-month (20 GiB approximately $2.30/month); illustrative 730-hour compute+storage is $248.31/month. This excludes retained Aurora and other backup/Secret/network/Lambda/monitoring costs, taxes and discounts. Publication/SKU/rate evidence is preserved under `test-output/rds-mysql-alignment-readonly-20261126T191755Z-7b583c24`.

The prior Transform UpdateFunctionCode denial remains unresolved; only generic ACCESS_DENIED was saved, so the exact AWS cause cannot be reconstructed. No update was resubmitted or IAM policy applied. This preparation created/modified/started no AWS resource, invoked no Prepare/data test, ran no SQL, deleted no resource/lock, committed/pushed nothing. Future gates: Joe settings, agreed new resource/security names and secure account/Secret bootstrap, runtime implementation/tests and new package, administrator permission review, explicit resource/deployment/test authorization. Implementation sequence, independent 998-row/14493.04/1-36-1 correctness checks, raw timing checks, costs and matched code+configuration rollback are in the linked plan.

## Paused read-only diagnosis complete - 2026-11-26

PAUSE RETAINED. Fresh STS verification matched `tcss562-dev`, account `803964124311`, exact `arn:aws:iam::803964124311:user/tlq-dev`, region `us-east-2`. Read-only RDS inspection confirmed Aurora MySQL `8.4.mysql_aurora.8.4.10`, one writer `tcss562-sync-writer` of burstable class `db.t4g.large` in `us-east-2a`; cluster and writer were both `available`. Writer pending modifications were empty, parameter groups in sync, private/encrypted, backup retention seven days. API StorageType projection was null and is not relabeled as an explicit Standard return.

Ohio orderability returned no `db.m7g.xlarge` for the exact current version, and no Aurora MySQL option when querying that class without an engine-version restriction. Non-burstable alternatives confirmed for the exact engine/current AZ include r6g/r7g/r8g large and xlarge, plus r6i.xlarge. Public On-Demand Standard compute prices per hour: r6g.large $0.260, r6g.xlarge $0.519, r7g.large $0.276, r7g.xlarge $0.553, r8g.large $0.276, r8g.xlarge $0.552, r6i.xlarge $0.580. These exclude storage/I/O/backups/transfers/taxes/discounts. Both Standard and I/O-Optimized prices, SKUs, effective dates and publication/hash evidence are preserved; no storage-mode change is proposed.

Denied operation: `lambda:UpdateFunctionCode` on `arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-transform`, one attempt. The saved wrapper retained only `ACCESS_DENIED`, NOT the original AWS error code/message/request ID or policy-layer reason. Exact AWS cause cannot be recovered from the saved evidence. Local policy sources have a west-only Transform write scope and Ohio Load/Query write scope, which is a review clue, not proof of live effective permissions. No update was resubmitted, no CloudTrail was added/queried and no IAM permissions probe was performed.

[The read-only findings and minimal administrator plan](PAUSED_READONLY_DIAGNOSIS.md) separates observed facts, price basis, evidence gaps and review-only change steps. Prefer existing administrator authority with no new developer grant. A later approved Transform code-only operation needs only the relevant exact-resource `lambda:UpdateFunctionCode` authorization; a separately approved writer resize uses administrator `rds:ModifyDBInstance` on the exact existing writer. No broad policy, PassRole/Secret access, function creation/configuration/URL change or developer RDS write grant is proposed. An Allow is not assumed to override any Deny. Instance-class change causes an outage and remains conditional on team agreement and explicit authorization; no modification command was executed.

Evidence: `test-output/paused-readonly-diagnostic-20261126T190252Z-2a5ff9e4`, including `diagnostic-summary.json`, cluster/writer/option responses, `candidate-comparison.json`, `price-evidence.json` and `denial-evidence-review.json`. Public catalog publication: `2026-11-26T15:30:47Z`, version `20261126153047`. Only STS/RDS reads, public-source retrieval and local documentation/evidence writes occurred. No cloud change, instance start, IAM edit, retry/rollback, SQL/Prepare/test/benchmark, round-lock deletion, commit or push. The 1K trial still has never started; no requests remain executing at this handoff. Custom handler timing remains NOT SAAF; clock skew is unmeasured.

## Timing rollout paused for database configuration alignment - 2026-11-26

PAUSED AT USER REQUEST. After the user reauthenticated, a fresh preflight verified account `803964124311`, exact identity `arn:aws:iam::803964124311:user/tlq-dev`, profile `tcss562-dev` and resource region `us-east-2`. Packet/rollback/frozen-source hashes passed, no old round lock existed, and both Aurora cluster and writer were `available` at preflight. Three function code hashes, RevisionIds, runtime/configuration, IAM/BUFFERED URLs and Load/Query v2 database bindings matched the documented baseline.

One RevisionId-protected `update-function-code` request for Transform was submitted. AWS rejected it with `ACCESS_DENIED`; it was not retried. Load and Query updates were not submitted. While that request's result was pending, the user requested a safe pause to align database instance configuration with the teammate before formal comparison. Clearly labelled local pause barriers were installed before subsequent function writes; they are not AWS metadata receipts.

Read-only reconciliation after the rejection confirmed all three functions remain `Active` / `Successful` with exactly the preflight code hashes AND RevisionIds. Transform remains `SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY=`; Load/Query remain `HSguhmj80FX3OZ9rNUHgfjOyzf/yewKZoz4yNhFlMFM=`. No code update was accepted. The deployment process has exited; no AWS update, read request or data invocation remains in flight at this handoff.

The 1K round NEVER STARTED. Prepare/Transform/Load/Query invocation counts are all zero; there is no new correctness or timing result to label as an old-database-configuration probe. No 10K/100K or repeated benchmark ran. No round lock was created or deleted. Database instance type/configuration, Prepare code, IAM/roles, Secrets and URLs were not modified. No resource start, automatic retry/rollback, commit or push occurred. Existing new/old packages, rollback copies and raw operation receipts are preserved.

Evidence directory: `test-output/timing-cloud-1k-20261126T185732Z-a0bddb16`; see `preflight-result.json`, `transform-update-intent.json`, `deployment-stop.json`, `pause-request.json`, `pause-reconciliation.json`, per-function `*-pause-state.json` and `execution-result.json`. The `load-before-update.json` and `query-before-update.json` files explicitly identify themselves as LOCAL PAUSE BARRIERS, not real before-update configuration snapshots. The earlier expired-session attempt remains separately preserved under `test-output/timing-cloud-1k-20261126T185227Z-2a36763e`.

Next work is paused pending the user's database-configuration alignment decision. Do not change instance type, expand permissions, retry the denied update, roll back, delete locks, call Prepare or start any round automatically. The prepared measurement remains custom handler UTC epoch-ms / monotonic timing, NOT SAAF; cross-execution-environment clock error is unmeasured.

## Authorized timing rollout stopped at authentication preflight - 2026-11-26

STOPPED BEFORE RESOURCE CHECKS OR DEPLOYMENT. The user authorized code-only updates to the three existing Ohio TLQ functions followed by exactly one 1K round, conditional on identity, packet/rollback hashes, function code/RevisionId, Aurora availability and lock checks. The single STS identity command with explicit `tcss562-dev` / `us-east-2` failed because the authentication session expired (`AUTH_SESSION_EXPIRED`). Expected account `803964124311` and exact `arn:aws:iam::803964124311:user/tlq-dev` were NOT verified. No fallback identity/profile, automatic login or command retry was used.

Local packet, rollback and frozen-source SHA-256 checks passed. No `.local-round.lock` existed before or after the attempt; none was created or deleted. Existing rollback ZIPs and old evidence remain preserved. Aurora cluster/writer status and current function code/RevisionIds were NOT checked because identity failed first; no current available/stopped or deployed-version claim is made.

Zero resource-read commands, code-update commands, Prepare/Transform/Load/Query invocations, database operations or cloud rounds were started. Correctness and timing verification did not run and no new cloud timing samples exist. Historical 1K/10K/100K reports remain unchanged and do not verify this timing release. There was no 10K/100K run, benchmark repetition, automatic rollback, resource start, IAM/configuration/URL/Secret change, commit or push.

Evidence: `test-output/timing-cloud-1k-20261126T185227Z-2a36763e/local-preflight.json`, `preflight-stop.json` and `execution-result.json`. No credentials, Secret values, authorization URLs or raw authentication/debug logs were saved. The existing new deployment packet and hashes remain ready for review; cloud functions remain unmodified by this attempt.

Next: the user must reauthenticate `tcss562-dev` interactively (login region `us-west-2`) without saving authorization URLs/debug logs, then explicitly resume a NEW preflight. Reverify exact identity in `us-east-2`, availability of BOTH Aurora resources (stop if unavailable; do not start), existing locks and all three current code hashes/RevisionIds before any write. Follow [TIMING_DEPLOYMENT.md](TIMING_DEPLOYMENT.md). Keep the originally requested single 1K, batch size 200, serial processing, one Prepare and no Load retry; none of that data-run authorization has been consumed by an invocation. Timing uses custom handler timestamps, not SAAF; cross-environment clock error remains unmeasured.

## Timing package ready for deployment review - 2026-11-26

BUILT AND PACKAGED LOCALLY; NOT DEPLOYED OR CLOUD-TESTED. No AWS call, real Prepare, database operation, cloud test, commit or push occurred during this preparation. This entry supersedes the earlier same-day packaging-blocked status while preserving its evidence.

The missing public Maven Central artifacts were downloaded after an approved host-network run resolved sandbox `Permission denied: getsockopt`. Resources plugin 3.4.0 and jar plugin 3.5.0 are now explicit in the POM; runtime dependencies are unchanged. The full final `mvn -B -ntp -o -Dmaven.repo.local=C:/Users/Vince/AppData/Local/Temp/tcss562-maven-repository package` succeeded offline with 109 Java tests and no failures/errors/skips. Local packaged-JAR smoke and client/verifier test evidence are saved in the new packet.

New artifacts in `test-output/timing-deployment-20261126`:

- `client-sync-tlq-timing.jar`: SHA-256 `2e38c6b40e2fefde4f19619a270dba607b32ebbb45f226e54c6b354d9df690e6`.
- `lambda-timing.zip`: SHA-256 `67909ac87ef815215e8a30c89e87447f736021b6716b69d23584af1c246f3668`; expected Lambda CodeSha256 `Z5CayH74FSFeijDInodEf3NgIbZxa2nSNYSvHCRvNmg=`.
- `sha256-manifest.json`, `package-provenance.json`, `compatibility-review.json`, source snapshot, build/test evidence and verified per-function rollback ZIP copies. Historical validated packages/reports are preserved unchanged.

Byte comparison confirms Prepare handler/database preparation, CSV conversion/batching, Load/Query services, both SQL resources and all third-party classes are unchanged from the validated runtime JAR. Prepare needs no update. The common new JAR also contains the pre-existing local AuroraV2InitHandler source, dormant for the three TLQ entrypoints; do not create/invoke Init. Only existing Ohio Transform/Load/Query need future code-only updates, with all configuration preserved. Timing uses custom handler UTC epoch-ms and monotonic clocks; SAAF is not integrated.

[The concrete deployment/rollback/one-1K packet](TIMING_DEPLOYMENT.md) contains identity and drift guards, exact artifact checksums, single-attempt RevisionId-protected code updates, code-only rollback and the future probe command. No command that calls AWS in that document has been executed. New `scripts/verify_timing_1k.py` performs a read-only exact-input CSV/Decimal recomputation, cross-checks the hash-pinned independent historical oracle, and can verify every saved query group plus the future round's timing correlation. Its reference-only precheck passed locally; no current cloud probe result exists. It is deliberately restricted to the known 1K CSV and does not approximate arbitrary MySQL collation.

Deployment, rollback, cluster start and one cloud 1K round each still require applicable explicit authorization. Keep one exclusive client, 200-row serial batches, exactly one Prepare, independent verification and failure-stop/no-retry. No S3/SQS/EventBridge/CloudTrail component or permission change is needed. The old pause note is not current AWS-state evidence.

## Local handoff timing implementation - 2026-11-26

LOCAL ONLY: cloud code has not been updated and the new timing contract has not been cloud-tested. No AWS call, real Prepare, database operation, deployment, commit or push was performed. See [the timing contract and one future 1K probe procedure](TIMING.md).

Context restoration checked the actual passing reports for 1K (998 rows, 5 batches, 1/36/1 groups, 14493.04), 10K (9998 rows, 50 batches, 1/51/5 groups, 1987117.96), and 100K (99998 rows, 500 batches, 1/56/136 groups, 15186617.30). Their PASSED/COMPLETE status remains historical functional validation, not a timing benchmark. Report paths/hashes and the validated old JAR hash are recorded in `test-output/timing-local-20261126/context-review.json`.

The deployed-version record is still the historical Ohio v2 runtime: Load/Query cutover used the validated ZIP (`HSguhmj80FX3OZ9rNUHgfjOyzf/yewKZoz4yNhFlMFM=`); Transform retained its earlier package (`SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY=`). No fresh AWS state is claimed. The old package-provenance NOT_DEPLOYED label and older not-yet-deployed/untested paragraphs predate the subsequent cutover and passing reports; they must not override the later evidence. The November 14 user-reported pause/reminder also does not establish current cluster status.

The local change adds first-statement UTC epoch-ms handler entry, monotonic Transform/Load/Query processing time, Transform completion T1, and Load-entry T2 minus forwarded T1. Existing run ID is the round ID; a bounded batch ID and T1 travel in signed HTTP metadata, leaving the 75-field payment body and SQL unchanged. Handoff includes Transform response delivery, client validation/file/process/authentication work and Load request delivery/scheduling. It is not SQS waiting or pure network latency. Negative values remain signed and flagged; no cross-environment clock-skew bound has been measured. No SAAF integration/start-time field exists in the inspected source/dependencies or SAAF-named entries in the validated historical JAR; no SAAF semantics are invented.

Existing step/HTTP/auth/validation, preparation, TLQ and total timing meanings are retained. New `timing.jsonl` saves safe raw invocation measurements; `summary.json` adds per-function and handoff Min/Max/Avg/sampleCount, coverage/completeness, and an explicit completed preparation-through-final-Query total alias. Missing older-handler measurements are unavailable, never zero or HTTP substitutes. Separate independent correctness verification remains required. Preserve batches of 200, serial execution, source duplicates, one Prepare, failure-stop/no-retry and exclusive-round locking.

Local verification: Java unit tests (including handler correlation, unchanged business bodies, invalid metadata before Load and signed negative latency) passed. Bash/HTTP and Python tests use synthetic data, local HTTP services, preparation/AWS/JDBC doubles and the unchanged existing Java CSV converter; no real Prepare or database is involved. Final counts and safe artifacts are recorded in `test-output/timing-local-20261126/validation.json`. The normal Maven lifecycle/full packaging was blocked by missing offline plugin dependencies; direct cached compile/test goals succeeded. Fresh local target classes exist, but no new deployment JAR/ZIP was produced; do not deploy or relabel the older target/validated JAR as containing these changes.

Future work requires explicit authorization: build/review a new versioned package, update code only on existing Ohio Transform/Load/Query (Prepare/configuration/IAM unchanged), verify hashes/state/identity, then authorize ONE 1K round. The linked procedure specifies exact input, 200-row sequential batches, one Prepare, three queries, sample counts 5/5/3 plus five handoffs, and complete comparison against the independently generated, hash-matched 1K oracle. The 100K SQL verifier is hard-coded for 100K and is not a 1K verifier. No 10K/100K repetition is authorized.

## End-of-day handoff - 2026-11-14 (America/Los_Angeles)

The Ohio v2 100K functional validation is PASSED / COMPLETE: 99998 acknowledged records in 500 sequential batches, exactly one Prepare, and complete overall/state/hospital SQL-reference comparisons (1/56/136 groups, total amount 15186617.30). This remains functional validation, not a formal benchmark. Existing reports, older evidence and rollback artifacts must be retained.

- Original reports: `test-output/ohio-v2-100k-functional-579e4804-c950-44c3-8672-da5d58349dc7/runs/run-20261114T072934Z-117ee3ce85d340939c9a5914ade5f02c/reference-verification.json` and the adjacent `summary.json`.
- Project archive: `test-output/archives/ohio-v2-100k-20261114-117ee3ce85d340939c9a5914ade5f02c`.
- Verified external backup: `C:/Users/Vince/projects/TCSS-562-CVS_AWS-backups/ohio-v2-100k-20261114-117ee3ce85d340939c9a5914ade5f02c`. Its 19 files include all query results, reports, sanitized configuration, manifest and backup receipt. This evidence snapshot predates the end-of-day pause note and has not been overwritten.

### Cluster pause and cost reminder

On **2026-11-14**, the user confirmed stopping `tcss562-sync-aurora` through Console. **USER-CONFIRMED ONLY: AWS has not been queried again to verify the resulting state or exact stop timestamp.** Do not describe this as a fresh API-confirmed stopped state.

Check the cluster **within six days, no later than 2026-11-20**. Aurora normally automatically starts a stopped cluster after seven days, approximately **2026-11-21** for this pause; the actual deadline depends on the service-recorded stop time. This is a documented reminder, not an installed scheduled action. Stopping compute does not remove possible continuing charges for database storage/backups, Secrets Manager secrets, or network resources such as the Secrets Manager VPC endpoint. Do not delete resources, secrets or old database data as an end-of-day cleanup.

### Next work and retained recovery commands

The next task is to agree formal benchmark conditions with the teammate: engine/schema/collation and SQL, dataset, batch size, concurrency, client location, cold/warm conditions, cache state, repetitions, and which preparation/TLQ/total timing boundary is used. The existing 1K, 10K and 100K correctness results are complete; **do not repeat correctness tests by default**. A new data run, including a benchmark run, requires explicit authorization and an exclusive client. Keep the old database and all reports for rollback/evidence.

The commands below are retained for future authorized recovery; none was executed during this documentation update. Login uses **us-west-2**; identity/resource operations and URL signing use **us-east-2**.

```powershell
Set-Location 'C:\Users\Vince\projects\TCSS-562-CVS_AWS'
aws login --profile tcss562-dev --region us-west-2
if ($LASTEXITCODE -ne 0) { throw 'Login failed; stop.' }
$identityText = aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --output json
if ($LASTEXITCODE -ne 0) { throw 'Identity check failed; stop.' }
$identity = ($identityText -join "`n") | ConvertFrom-Json
if ($identity.Account -ne '803964124311' -or $identity.Arn -ne 'arn:aws:iam::803964124311:user/tlq-dev') { throw 'Unexpected identity; stop.' }
aws rds describe-db-clusters --db-cluster-identifier tcss562-sync-aurora --profile tcss562-dev --region us-east-2 --query 'DBClusters[0].{Cluster:DBClusterIdentifier,Status:Status}' --output json
```

Only after renewed start authorization and confirmation that the existing cluster is stopped:

```powershell
aws rds start-db-cluster --db-cluster-identifier tcss562-sync-aurora --profile tcss562-dev --region us-east-2 --query 'DBCluster.{Cluster:DBClusterIdentifier,Status:Status}' --output json
if ($LASTEXITCODE -ne 0) { throw 'Cluster start failed; stop without retry.' }
aws rds wait db-cluster-available --db-cluster-identifier tcss562-sync-aurora --profile tcss562-dev --region us-east-2
if ($LASTEXITCODE -ne 0) { throw 'Cluster availability not confirmed; stop.' }
aws rds wait db-instance-available --db-instance-identifier tcss562-sync-writer --profile tcss562-dev --region us-east-2
if ($LASTEXITCODE -ne 0) { throw 'Writer availability not confirmed; stop.' }
```

After benchmark conditions are agreed and a single future round is explicitly authorized, the existing synchronous entry is:

```powershell
$env:AWS_MAX_ATTEMPTS = '1'
& 'C:\Program Files\Git\bin\bash.exe' scripts/tlq-round.sh `
  --csv test-data/100K_RECORDS.csv --batch-size 200 `
  --auth aws-iam --profile tcss562-dev --region us-east-2 --timeout-seconds 60 `
  --prepare-url https://xl72e6jctn67akchdqbxy4yfyu0cxdze.lambda-url.us-east-2.on.aws/ `
  --transform-url https://ctzkgzwmo5wmvgbv3u5kao4fgq0ouqst.lambda-url.us-east-2.on.aws/ `
  --load-url https://g4q3okzlbvf6wglm7wvspvirnu0clrwz.lambda-url.us-east-2.on.aws/ `
  --query-url https://u3flfvylmu7yjjyafbnz4almmq0cemac.lambda-url.us-east-2.on.aws/ `
  --jar test-output/aurora-round-v2-validated-20261113-8b65797a/client-sync-tlq-v2.jar
if ($LASTEXITCODE -ne 0) { throw 'Round failed; preserve lock/evidence and reconcile. Do not retry.' }
```

This retained command uses the current 200-row sequential settings; it does not by itself declare agreed formal benchmark conditions. It invokes Prepare once and rebuilds only `tcss562_sync_v2.payments_raw` and `tcss562_sync_v2.loaded_destination_objects`, then appends all Load batches and runs the three queries. It does not target the old database. No Load or uncertain-commit retry, automatic restart, overlapping run, or blind lock deletion is permitted.

For historical reproducibility only, the complete correctness wrapper remains `& .\scripts\validate-ohio-100k.ps1`; it uses the shared SecureString/explicit-java-path launcher for both local precheck and final SQL reference, and prompts for the local password separately at each stage. Do not run this wrapper again unless a correctness rerun is explicitly requested. Do not read passwords, secret values or authentication debug logs during recovery.

Today's final action was documentation only: no AWS call, database operation, test rerun, commit or push.


## Ohio v2 100K functional validation passed - reviewed 2026-11-14

Run run-20261114T072934Z-117ee3ce85d340939c9a5914ade5f02c completed on 2026-11-14 UTC with PASSED/COMPLETE independent reference verification and a PASSED client summary. Exactly one Prepare was followed by 500 sequential Transform/Load pairs (499 x 200 plus 198 acknowledged records), then overall/state/hospital Query. All 99998 records were acknowledged; no failed/unfinished steps, duplicate Load attempts or automatic Load retries were recorded. All saved query responses match the independent verifier's actual results: overall 1 group, state 56 groups, hospital 136 groups, total amount 15186617.30.

The independent verifier loaded the same SHA-256-checked source CSV into a local MySQL 8.4.9 connection-scoped temporary teammate table and executed the original SQL. MySQL utf8mb4_0900_ai_ci collation weights matched complete group sets, counts and sums; no client lower() approximation was used. The 136 hospital groups correctly include case-equivalent names from 141 raw spellings. Local reference TLS used TLS_AES_256_GCM_SHA384. No persistent local reference table writes occurred; that statement does not negate the intended cloud Prepare/Load writes during the original run.

Preparation server time: 6190.084424 ms; preparation HTTP round trip: 7768.532 ms; TLQ: 4150005.945 ms; total preparation-through-final-Query: 4161416.489 ms (69 min 21.416 sec). Independent local reference work is outside these cloud timings. These are functional-validation measurements, not formal benchmark results; the final comparison timing boundary remains a team decision. The success path released its round lock; none was present at review. Only fixed v2 tables were targeted by the pipeline; no old-schema operation is recorded, and no live old-data inventory was performed during this review.

Original evidence remains under test-output/ohio-v2-100k-functional-579e4804-c950-44c3-8672-da5d58349dc7/runs/run-20261114T072934Z-117ee3ce85d340939c9a5914ade5f02c. A selected evidence archive (reports, all three full query outputs, metrics and sanitized configuration/provenance) is preserved under test-output/archives/ohio-v2-100k-20261114-117ee3ce85d340939c9a5914ade5f02c; its external backup target is C:/Users/Vince/projects/TCSS-562-CVS_AWS-backups/ohio-v2-100k-20261114-117ee3ce85d340939c9a5914ade5f02c. See the archive manifest and backup-receipt.json for verified copy status. Earlier reports and rollback artifacts remain untouched. This review did not rerun tests, call AWS, commit or push.


## Ohio v2 10K functional validation passed - 2026-11-13

Run run-20261114T064312Z-0bec992f830e4dd5886b4dd28b84eee4 completed exactly one Prepare, 50 sequential Transform/Load pairs (49 x 200 plus 198 committed rows), then overall/state/hospital Query. Independent Python CSV/Decimal recalculation verified every group label, COUNT and SUM: 9998 rows, overall 1987117.96, 51 state groups and five hospital groups. Source CSV and validated JAR hashes were checked. No Load retry or 100K run occurred. This is cloud functional validation, not a benchmark. Server preparation took 614.065696 ms, preparation HTTP round trip 1021.4 ms, TLQ 486965.173 ms, and total 490571.393 ms. The normal success path released its own lock. Evidence: test-output/ohio-v2-10k-functional-5b5e1973-3650-4ba2-af09-62f9299cfbca/verification.json.

Existing reports and rollback artifacts remain preserved. Only the two fixed v2 tables were preparation targets; no old-schema operation or direct old-data inventory occurred. Both cluster and writer were available and the explicit tcss562-dev identity matched tlq-dev before execution. The prior 1K cloud functional validation remains separately archived.


## Ohio v2 1K functional validation passed - 2026-11-13

Run run-20261114T063912Z-9abb789985be44c8af6885d2cd4b0c10 completed exactly one Prepare, five sequential Transform/Load pairs (200/200/200/200/198 committed rows), then overall/state/hospital Query. Independent Python CSV/Decimal recalculation verified every group label, COUNT and SUM: 998 rows, overall 14493.04, 36 state groups and one hospital group. The same source CSV hash and previously validated JAR were checked. No Load retry or larger dataset was used. This is cloud functional validation, not a benchmark. Server preparation took 6244.423245 ms, preparation HTTP round trip 7919.367 ms, TLQ 78965.057 ms, and total 89398.754 ms. The normal success path removed its own empty round lock. Evidence: test-output/ohio-v2-1k-functional-14a6071d-7b42-4e62-ae8d-bea6d3f9da0f/verification.json.

The earlier 403 report remains preserved. Its exact AWS IAM Function URL rejection body, reviewed handler response codes, user-confirmed exclusive client and elapsed timeout reconciled it as not entering the handler. Only that failed run's empty project lock was removed non-recursively before the newly authorized run. No log/metric access or permission expansion was needed. The pipeline targeted only the two v2 tables; no old-schema operation or direct old-data inventory occurred. 10K/100K remain unrun.


## Ohio v2 1K functional attempt blocked by URL permissions - 2026-11-13

Cluster and writer were both available, and the explicit tcss562-dev identity matched tlq-dev. The single authorized attempt run-20261114T063056Z-b7af75d08faa4166bb9349b66e0bf3fe sent exactly one Prepare request, which returned HTTP 403 stating that Function URL invocation requires lambda:InvokeFunctionUrl and lambda:InvokeFunction. The pipeline stopped without retry; zero Transform, Load or Query requests were sent. The lock is retained and no automatic recovery is authorized. Handler execution and database state were not independently established; no cleanup success is claimed.

The independent CSV oracle contains 998 rows, overall sum 14493.04, 36 state groups and 1 hospital group. Actual aggregate comparison was not run. Evidence: test-output/ohio-v2-1k-functional-8367c89d-7d98-4ad6-890c-7b10d3886ea8/verification.json. Server preparation/TLQ/full-round durations are unavailable; the failed attempt lasted 2825.562 ms, including a 329.418 ms Prepare HTTP round trip. This is a blocked functional validation attempt, not a benchmark or a passing correctness result. No permissions were expanded; no 10K/100K run was attempted.


## Runtime Load/Query cutover complete - 2026-11-13

Authorized updates used tcss562-dev in us-east-2 after verifying account 803964124311 and arn:aws:iam::803964124311:user/tlq-dev. Existing tcss562-sync-load and tcss562-sync-query now use the previously validated runtime ZIP and DB_NAME=tcss562_sync_v2. Both were verified Active/Successful with the exact expected code hash. Full configuration comparison confirmed all other fields unchanged apart from normal update metadata; Function URL configurations were unchanged. Secret ARNs, roles, handlers and network configuration are preserved. RevisionId guards and single-attempt AWS writes were used. No function invocation, Prepare call, cleanup, SQL or data test occurred. Old database data and rollback artifacts remain preserved. Evidence: test-output/ohio-v2-runtime-cutover-20261113/deployment-result.json.

The actual Prepare URL is saved as prepare_url in ignored local .env.ohio-v2. Source that file explicitly before supplying the existing --prepare-url argument; the client does not automatically load it. Saving this configuration does not invoke Prepare. Cloud functional validation remains pending and must not be represented as passed.


## V2 cloud initialization complete; runtime cutover pending

User confirmed initialize-v2 returned INITIALIZED/COMPLETE and verify-v2 returned VERIFIED/COMPLETE. The user also confirmed removal of V2InitTemporarySecretReads, the temporary Init endpoint statement, and the Init function. These are user-reported cloud results, not independently API-verified by the agent. Do not repeat initialization. Preserve the old database, old grants, reports and rollback artifacts.

Next deployment uses the existing validated runtime ZIP test-output/aurora-round-v2-validated-20261113-8b65797a/lambda-v2.zip, not the Init-only ZIP. Add runtime tcss562-sync-prepare-round with its dedicated role, exact own Secret and IAM-authenticated Function URL; reuse the application VPC/subnets/SG. Update existing Load/Query code and only DB_NAME to tcss562_sync_v2, preserving their existing Secrets, roles, handlers, URLs and all other settings. Transform remains unchanged. Pause clients through the cutover; deploy alone does not invoke Prepare or alter database rows. Runtime changes are presented for review before cloud execution.


## Current v2 Init implementation - 2026-11-13

The user-approved generated-password workflow is now implemented locally in AuroraV2InitHandler. Secrets Manager generates the dedicated Prepare password; the restored temporary tcss562-sync-init reads only its exact temporary Secret grants and creates v2 without altering old data. Existing RuntimeOnly remains unchanged. Ten new isolated local tests passed; no AWS call or SQL execution occurred, and previous real-MySQL tests were not repeated. This is local functional validation using doubles, not live Aurora verification. Evidence and the Init-only package are under test-output/v2-init-local-20261113. Old reports, backups and the validated runtime ZIP remain preserved.

The former unresolved administrator-entry/password-delivery gate is superseded by the explicit approved temporary Init design. Follow [the consolidated existing administrator packet](aurora/v2-admin/README.md) for the exact generated Secret, temporary IAM/endpoint increments, initializer deployment, synchronous verification and mandatory revocation/deletion sequence. No cloud application is authorized by this documentation update.


## Current read-only cloud preparation - 2026-11-13

The authorized Ohio read-only audit reverified `tcss562-dev` / account `803964124311` / `arn:aws:iam::803964124311:user/tlq-dev`. Existing Transform, Load and Query code backups and safe complete environment snapshots are archived under `test-output/ohio-v2-readonly-20261113`. Each rollback ZIP is byte-identical to the live CodeSha256, verified against preserved local artifacts without requesting code-download authorization URLs. All three functions were Active / Successful; Load/Query still point to the old `tcss562_sync` database. The core code/environment rollback evidence is complete; auxiliary settings are not all readable.

The existing cluster `tcss562-sync-aurora` and writer `tcss562-sync-writer` are BOTH STOPPED. They remain private/encrypted with deletion protection. The two existing stacks are CREATE_COMPLETE, and the existing Secrets endpoint is Available with private DNS and the same application subnets/security groups. No cluster, function, database, permission or resource state was changed.

The completed audit records 41 scoped items (22 readable, 19 denied), plus two successful endpoint-policy/security-group reads. Denials cover old-function concurrency/resource policies/versions/aliases, Load/Query role-policy listings, and metadata for the proposed preparation function/role/secret. Do not infer absence from AccessDenied, or treat the overall deployment preflight as fully passed. SQL database-name availability, user/grant state and a private administrator SQL entry remain unverified because no database connection or Aurora start was attempted.

A concrete additional upgrade requirement was discovered: the existing Secrets VPC endpoint policy does NOT admit the new preparation role/secret. Append a separate exact-new-role/exact-new-secret GetSecretValue Allow after administrator review; do not put the preparation role into the old statement that also covers master-secret resources, and preserve all old statements. The policy backup, narrow DRAFT fragment and two non-secret bootstrap SQL review files are in the evidence directory; none was applied/executed.

[The single-window execution checklist](aurora/OHIO_V2_EXECUTION_CHECKLIST.md) consolidates administrator read-gap/private-entry confirmation, separate start/write authorization, one new database on the EXISTING cluster, precise account/grants/secret/role, the endpoint-policy amendment, preparation function and invocation access, and code/DB_NAME-only Load/Query cutover. Old data, function settings and all prior reports remain retained. Local tests were not repeated; no Secret value, database password or arbitrary environment value was read; no AWS write, Lambda invocation, Aurora start, SQL execution, commit or push occurred.

## Current milestone - 2026-11-13: real local Prepare handler passed

The user ran `LocalPrepareValidationMain` with the existing local account. The latest original report is `test-output/local-prepare-real-8b65797a-15a3-4a1d-aa9b-75ab85408d04/verification.json`: PASSED / COMPLETE, scope LOCAL_REAL_PREPARE_HANDLER_AND_MYSQL_FUNCTIONAL_ONLY_NOT_BENCHMARK. Offline review checked all three preparation observations, every saved CSV reference group against every HTTP result group, batch completion ordering, and the expected failed-run summary. This update did not reconnect to MySQL, repeat tests, start Aurora, or call AWS.

The actual `RoundPrepareUrlHandler`, Transform, Load and Query handlers ran over loopback HTTP with real JDBC only to `127.0.0.1:3306/tcss562_round_it`. A fixed local adapter supplied the existing account's in-memory password; cloud IAM, Secrets Manager, VPC and Aurora paths were not exercised. The previous local CLI-preparation reports remain separate historical evidence.

| Consecutive round | Run ID | Rows / batches | Prepare requests | Overall / state / hospital groups | Overall SUM (USD) |
|---|---|---|---:|---|---:|
| 1K | `run-20261113T210134Z-37ddf017b5214438922540b16321a831` | 998 / 5 | 1 | 1 / 36 / 1 | 14493.04 |
| 10K | `run-20261113T210215Z-e93fb356042e476cb2943996eb071ae2` | 9998 / 50 | 1 | 1 / 51 / 5 | 1987117.96 |

Both preparations reported empty tables before Transform. The second round records `priorRunRows=0`, so the first round's rows were removed rather than accumulated; the final successful round had 9,998 rows, not 10,996. All 75 fields and run/source provenance matched the respective CSV. Every query group was checked against independent CSV BigDecimal COUNT/SUM arithmetic, not another execution of the aggregate SQL. The input hashes match the earlier validated 1K/10K datasets. Server was MySQL 8.4.9 with database collation `utf8mb4_0900_ai_ci`. The independent reference uses exact input labels for these datasets; no general MySQL Unicode-collation model is claimed.

The controlled failure used a real closed JDBC connection before DDL. The real Prepare handler returned HTTP 500, and the client issued zero Transform, Load or Query requests. The harness rechecked all second-round stored fields/provenance and reported 9,998 rows unchanged. The expected negative pipeline summary remains FAILED / exit 1; only the enclosing assertion that the failure was handled correctly is PASSED. Do not relabel or retry that failed pipeline. All 119 handler observations reconcile to 14 first-round requests, 104 second-round requests and one failed Prepare.

### Lock reconciliation and evidence retention

The report records `failureLockRetained=true` and `expectedFailureLockReconciledByHarness=true`: the harness removed its own empty lock only after proving no downstream calls or data changes. On this review, `.local-round.lock` was already absent. A read-only socket inventory found no listener or TCP connection for the recorded test port 53602. Unrelated Java/Bash processes were not stopped or modified. No lock, database row or other data was deleted during this review. Database-state evidence is the completed harness verification, not a fresh database query. See `lock-reconciliation.json` in the archive for the point-in-time audit.

Archive: `test-output/archives/local-prepare-real-20261113-8b65797a-15a3-4a1d-aa9b-75ab85408d04`. Ninety original report/acknowledgement/manifest/metrics/query files were copied byte for byte; 97 copied/derived files are covered by the SHA-256 manifest, excluding the manifest itself. All 67 previously recorded original report files remained unchanged. Raw datasets, CSV batches, transformed detail payloads, credentials and original runtime configuration are excluded. The expected failure response and FAILED summary are preserved. This is a report archive, not a database backup.

The tested JAR SHA-256 is `62e11aebbce6004e3cc5816baed82a43c88c9a12f3d67824477040adfa38e607`, matching the current local build. The prior cloud candidate contained a different JAR and is preserved without being promoted as the tested artifact. A new candidate `test-output/aurora-round-v2-validated-20261113-8b65797a/lambda-v2.zip` was packaged from this exact verified JAR plus the byte-identical previously reviewed public truststore, with `package-provenance.json` and `sha256-manifest.json` beside it. No rebuild, test rerun, cloud upload, or retrieval of a cloud rollback artifact occurred during repackaging. The candidate remains undeployed and unverified on Aurora.

### First actual cloud upgrade action, not executed

Perform only the explicit Ohio read-only identity check below before any further cloud preparation. It does not require Aurora to be running:

```bash
aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --query '{Account:Account,Arn:Arn}' --output json --no-cli-pager
```

Require account `803964124311` and exact ARN `arn:aws:iam::803964124311:user/tlq-dev`. Stop on any mismatch; do not fall back to default/root. After that gate, the next upgrade prerequisite is read-only capture of the old Load/Query rollback configuration and code hashes. The approved architecture remains the EXISTING Aurora cluster plus new database `tcss562_sync_v2`, retaining all old `tcss562_sync` data. Creating the database, users/grants, secret/role/preparation function and updating application functions remain future separately authorized writes. [The consolidated checklist](aurora/OHIO_ROUND_UPGRADE_PLAN.md) describes that single upgrade; no new deployment framework is added. No AWS call, Aurora start, cloud write, commit or push occurred in this documentation/archive session.

## Local implementation update: single Ohio v2 upgrade

The user selected `tcss562_sync_v2` within the EXISTING Aurora cluster; no second cluster or migration/deletion of old data is authorized. Necessary local implementation is now present: `RoundPrepareUrlHandler`, fixed two-table cloud preparation with a dedicated `tlq_prepare_v2` secret/account, the Bash once-per-round signed preparation call, exact `tcss562-dev`/Ohio identity guards, and v2-only Load/Query deployment/target settings. The localhost validation entry remains isolated. No generic deployment framework or automatic administrator bootstrap was added. [The consolidated upgrade checklist](aurora/OHIO_ROUND_UPGRADE_PLAN.md) is authoritative for one-time database/table/user/grant/secret/role/function operations and rollback; it supersedes earlier statements that the cloud preparation/client implementation is missing. Cloud resources and data have NOT been changed, and the new code has not run on Aurora. Seven new Java and seven new Python/Bash offline cloud-path tests passed; the passed local 1K/10K and earlier test suites were not rerun. Candidate ZIP and SHA-256 manifest are under `test-output/aurora-round-v2-upgrade-20261113`; no cloud rollback artifact was downloaded.

## Current handoff - 2026-11-13: teammate-aligned local real-MySQL validation

This section supersedes earlier implementation-status and amount-rule notes. The 2026-11-10 Ohio deployment and its validation remain historical evidence for the older schema/query contract; they have not been upgraded or rechecked here. No current Aurora running/stopped state is inferred from that inventory. The old reproduction commands below are historical and must not be run with the new package against the old tables.

### Confirmed local implementation and results

The current contract is `src/main/resources/aurora/payment_aggregates.sql`: the teammate DDL, TRIM/REGEXP/DECIMAL(30, 2)/ELSE 0 amount expression, and overall/state/hospital COUNT/SUM queries with the original SQL labels. The Bash client still performs synchronous HTTP Transform -> Load -> Query. Preparation runs once before the batch loop, drops/recreates only the two local `tcss562_round_it` tables, and never deletes a database. Load appends with per-batch transactions, retains source duplicates, and never automatically retries. `run_id` is retained for tracing, not query filtering; `source_object_key` is the input basename plus batch number. The tracker table is created but not populated. A retained local lock stops overlapping/restarted failed rounds.

The user manually ran the new workflow against `127.0.0.1:3306/tcss562_round_it`. Both original `verification.json` files are PASSED / COMPLETE. Offline report review confirmed every saved aggregate group against its recorded read-only reference, all count totals, successful per-batch acknowledgements, and the complete Transform/Load/Query sequence. The verifier records all 75 fields and provenance matching the CSV and an empty object tracker.

| Local workload | Batches | Verified rows | Overall SUM (USD) | Overall groups | State groups | Hospital groups |
|---|---:|---:|---:|---:|---:|---:|
| 1K | 5 | 998 | 14493.04 | 1 | 36 | 1 |
| 10K | 50 | 9998 | 1987117.96 | 1 | 51 | 5 |

- 1K run: `run-20261113T193924Z-a4fc41259e2f4a548e5dfc652545300c`; input SHA-256 `1124b3cff316c6ddd778cf3cf5d0e25ef94db3d56655a2dabb90c72fb655b1e2`.
- 10K run: `run-20261113T194111Z-a73976c2114a498ebb8065933cd2ad54`; input SHA-256 `06827e230333fa29d4a28a254de38871c1199c70025711b8970a6c6fb2003fd0`.
- Original evidence root: `test-output/local-round-real-85c0ac3fa75c4597bf9a542e959c4ae7`.
- Server: MySQL 8.4.9; database collation `utf8mb4_0900_ai_ci`. Recorded SQL mode: `ONLY_FULL_GROUP_BY,STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION`.

| Local workload | Preparation (ms) | TLQ (ms) | Total including interactive preparation (ms) |
|---|---:|---:|---:|
| 1K | 75.9663 | 22464.232 | 72733.035 |
| 10K | 75.5665 | 168158.637 | 1607517.123 |

These are functional observations, not formal benchmark samples. Preparation measures the DDL preparation call including its connection/engine check; TLQ covers the HTTP stages and client orchestration after preparation acknowledgement. Total also includes password waiting, local preparation process startup/preflight and stage transitions, so it must not be treated as pure processing latency. The reference observer reruns the exact teammate SQL on fresh read-only connections and compares every HTTP result row; it is not an independent second implementation of MySQL regex, collation, or CAST semantics. Source-row equality and full-table row counts are separately checked. This local success does not establish the new contract on Aurora.

### New report archive and preservation

Archive: `test-output/archives/local-round-real-20261113-85c0ac3fa75c4597bf9a542e959c4ae7`. It contains 79 byte-for-byte copies of original reports, metrics, batch manifests, Load acknowledgements, query requests and all aggregate responses, plus derived metadata and review notes. `archive-review.json` records per-file provenance and workload details. `sha256-manifest.json` covers 84 copied/derived files, excluding the manifest itself. Original `run.json` files are not copied; derived `run-metadata.json` summaries omit endpoint/executable configuration. Raw datasets, CSV batches, transformed detail responses, credentials and authentication logs are excluded.

All 56 prior verification/summary/preparation files recorded in `prior-report-sha256.json`, including the original new runs, were checked unchanged after archival. Earlier local, Ohio and external correctness archives and existing Git archives were not replaced or relabeled. This is a report archive, not a database backup. It is inside ignored `test-output/archives`; no external backup copy or Git commit is claimed.

### Ohio next step: reviewed plan only

[Ohio round upgrade plan](aurora/OHIO_ROUND_UPGRADE_PLAN.md) lists the implementation gaps, exact responsibility/permission separation, and a proposed parallel database `tcss562_sync_v2`. Preserve `tcss562_sync` and all old cloud rows; switch the new Load/Query database binding to the new schema rather than altering, renaming, truncating, or dropping the old table. Creating the new schema/user/grants and all function/IAM/secret changes require later explicit authorization.

The proposed single Bash entry calls a separate VPC preparation Lambda once before Transform/Load batches; only that preparation identity receives CREATE/DROP on the two v2 tables. Load keeps SELECT/INSERT on its v2 table; Query keeps SELECT. The local localhost-only preparation command cannot be used for Ohio. Cloud preparation, signed-client orchestration and v2 database guards/configuration are now locally implemented as noted above; cloud bootstrap/deployment remain pending. A fresh candidate ZIP is staged at `test-output/aurora-round-v2-upgrade-20261113/lambda-v2.zip`; it has not been uploaded or run in AWS. Keep the old Init/master-secret workflow out of this cutover. Existing Ohio resources were not inspected or modified during this update.

Formal paired experiments, teammate runtime/configuration alignment, statistical/cost evidence and the final course report remain open as described in the historical course-deliverable table. Next work is review of the new preparation entry and data-preserving cloud cutover, not an Aurora start or an experimental rerun. Current session performed local report reads, archive copies/checks and English documentation updates only: no SQL execution, database connection, AWS calls, cloud writes, builds/tests, commit or push.

## Historical handoff before pause - 2026-11-10

### Completed work

The client-synchronous Java 21 TLQ pipeline is deployed in Ohio. Transform, Load, and Query are Active and expose AWS_IAM/BUFFERED Function URLs. Transform uses the same package as the preserved Oregon function. The Aurora schema and TLS application users were initialized and verified. The operator revoked Init's temporary master-secret permission and removed the Init function.

| Ohio correctness run | Batches | Committed and queried rows | SUM (USD) | AVG (USD) | Client wall time |
|---|---:|---:|---:|---:|---:|
| 1K | 5 | 998 | 14493.04 | 14.5221 | 50.733 s |
| 10K | 50 | 9998 | 1987117.96 | 198.7515 | 278.424 s |

Each run used a distinct run ID. All counts and aggregates matched independent CSV calculations. Each Load request was sent once. The earlier 200-row Ohio and cross-region checks also passed. These runs are correctness validation and are excluded from the formal benchmark.

The separate backup at `C:/Users/Vince/projects/TLQ-Backups/ohio-correctness-20261110T230555Z` contains 13 original archive files. Ten copied reports, query files, and metrics files were compared byte for byte with the repository originals. Both configuration summaries were checked against their run metadata. The SHA-256 manifest covers these 13 files. Repository source evidence remains under `test-output/aurora-deploy/ohio-full-20261110T230555561044Z`.

### Remaining deliverables and experiments

Reviewed the local professor handout `TCSS462_562_f2026_Term_Project.pdf`, version 0.10, pp. 2-3, 6, 9-11 and 13-14, and `TCSS 562 - Team 3 Project Proposal.pdf`, pp. 1-4.

| Classification | Open work | Evidence and completion criterion |
|---|---|---|
| Required by the course | Compare at least two implemented designs with identical inputs and matched conditions. | Client-synchronous Ohio is validated. Obtain the teammate's S3-event deployment and equivalent output evidence. Run a paired experiment with a shared completion definition and equivalent processing. Team-side deployment and results have not been independently verified here. |
| Required by the course and proposal | Collect formal performance and cost evidence. | Evaluate at least the course minimum of 2-3 metrics. The proposal names per-function execution time, end-to-end latency, data/DB throughput and latency, and hosting cost. Record Lambda execution/billed time separately from client round-trip time. Use repeat runs, report mean, standard deviation and CV, and compare equivalent fixed-workload cost. Existing correctness timings alone do not fulfill this work. |
| Required by the course | Write the TCSS 562 final IEEE or ACM conference-format report. | Describe both implemented designs, background and related work, methods, and cost/performance findings with analyzed tables and figures. The handout lists December 18, 2026 as tentative and says later details will follow. |
| Required, completion unknown | Check written project check-in status. | The handout specifies one graded written check-in. Verify the team submission in Canvas. A local proposal PDF establishes the document exists, not its submission or approval status. |
| Proposal scope, confirm with team/instructor | Resolve the SQS variant, backend comparison and scale commitment. | Proposal p. 1 lists client-side, S3-event and message-queue flows, then pp. 3-4 refer to two implementations. The workplan names Aurora and DynamoDB while the current team plan uses independent Aurora clusters. The proposal starts at 100K and aims for 10M; the largest confirmed run here is 9,998. Agree which variants and workload sizes remain deliverables and whether the scope change needs approval. |
| Confirm before the benchmark | Align configuration and semantics. | Match dataset/hash, batch policy, transform and query rules, result delivery boundary, region, Java runtime/architecture/memory, DB class/engine/storage and cold/warm protocol. Record differences that cannot be held constant. Verify acceptance of client-carried JSON and retained medical-record duplicates as adaptations of the handout's sales CSV/S3 and unique-key example. Confirm the CV convention with the instructor. The handout prints mean divided by standard deviation, while the usual CV is standard deviation divided by mean. |
| Suggested | Use paired/interleaved repeats and an optional significance test. | Set sample count and warm-up policy in advance. Consider a larger authorized workload and scale hosting cost to a meaningful fixed workload. The handout encourages statistical tests rather than requiring a specific one. |
| Confirm submission format | Presentation and source submission. | Proposal p. 4 plans slides and rehearsal. The handout explicitly requires a 10-15 minute recorded video for TCSS 462 and a written report for TCSS 562. Confirm any later TCSS 562 presentation, GitHub, or Canvas instructions before treating them as required. |

### Exact commands for a later authorized run

Use Git Bash at the repository root. Login uses Oregon (us-west-2). The current experimental deployment and all three request signatures use Ohio (us-east-2). Select the existing tlq-dev browser identity if login is needed.

```bash
aws login --profile tcss562-dev --region us-west-2
python deployment/aurora/deploy.py identity
```

The identity check must show `arn:aws:iam::803964124311:user/tlq-dev`. After authorization to write new run data, the following is the known command for reproducing the already completed correctness workloads. It is reference material for resumption and was not executed during archival.

```bash
(
  set -euo pipefail
  python deployment/aurora/deploy.py identity
  endpoint() {
    aws lambda get-function-url-config --function-name "tcss562-sync-$1" \
      --profile tcss562-dev --region us-east-2 --no-cli-pager \
      --query FunctionUrl --output text
  }
  transform_url=$(endpoint transform)
  load_url=$(endpoint load)
  query_url=$(endpoint query)
  for csv in 1K_RECORDS.csv 10K_RECORDS.csv; do
    bash scripts/tlq-sync.sh --csv "$csv" --batch-size 200 --auth aws-iam \
      --profile tcss562-dev --region us-east-2 \
      --transform-url "$transform_url" --load-url "$load_url" --query-url "$query_url"
  done
)
```

Each invocation allocates a new run ID. A failed or uncertain Load stops that run. Preserve the output directory and reconcile the run ID before deciding whether to start another run. The two client exits in the reference command gate orchestration success. Independently compare count and Decimal-based sum/average against the input before accepting a reproduction or a benchmark sample.

### Actual cloud configuration and pause costs

A credential-free point-in-time configuration is archived as `pause-state/cloud-configuration.json`. The 2026-11-10 UTC read-only inventory found one available encrypted, private `db.t4g.large` writer in `us-east-2a`, Aurora MySQL `8.4.mysql_aurora.8.4.10`, seven-day backup retention and deletion protection. The stack requests Aurora Standard and the RDS projection returns null for StorageType. The Secrets Manager interface endpoint is available with private DNS and two subnets in distinct AZs. Two app Secret metadata records were present and RDS reported the managed master Secret active. The scoped cluster snapshot listing returned zero items. This check does not establish zero automated-backup storage.

Three Ohio Lambdas and the Oregon Transform were Active, Java 21/x86_64, 512 MiB, 30 seconds, AWS_IAM/BUFFERED. Load and Query use reserved concurrency 2. Existing deployment records specify seven-day log retention. The current profile could not read log-group bytes or the Aurora VolumeBytesUsed metric, so storage and logs remain unmeasured. This was scoped project inventory, not an account bill.

Use the documented Ohio unit rates checked on 2026-11-09, before credits, taxes, and variable usage.

| State | Writer | Two-AZ endpoint | Three Secrets | Base estimate |
|---|---:|---:|---:|---:|
| Current, writer running | $0.146/hour | $0.020/hour | about $0.04/day | about $4.024/day |
| Cluster stopped, endpoint retained | $0 | $0.020/hour | about $0.04/day | about $0.52/day or $3.64 for seven days |

Add actual Aurora storage at $0.10 per GB-month, plus any billable backup or snapshot storage and CloudWatch log storage. For example, 10 GB adds about $0.033/day using a 30-day estimate. Requests, I/O, endpoint data, CPU surplus, and log ingestion are usage-based. Reserved concurrency is a capacity limit rather than paid prewarming. CloudWatch storage quantities and the actual billing total require billing or metric access.

### Pause and resume while retaining data

1. During a client-only pause, leave the stack in place and stop issuing client requests. This archive did not change resource state, so the running estimate still applies.
2. For a later separately authorized cost pause, wait for in-flight work to finish. In the administrator Console in Ohio, select the RDS cluster `tcss562-sync-aurora` and use **Actions > Stop temporarily**. Wait for **Stopped** and record the stop time. Retain the data, endpoint, Secrets, Lambdas and stacks. Aurora automatically starts after seven days, so plan the next check before that deadline.
3. To resume a stopped cluster, select that exact cluster and use **Actions > Start**. Wait until the cluster and writer are **Available**, then refresh login if necessary and verify identity. Use the existing Lambda endpoints. Retain the validated schema and app users and skip Init. Start formal experiments only after the shared benchmark protocol and workload scope are agreed.

References: [Aurora stop/start](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-cluster-stop-start.html), [Aurora pricing](https://aws.amazon.com/rds/aurora/pricing/), [PrivateLink pricing](https://aws.amazon.com/privatelink/pricing/), and [Secrets Manager pricing](https://aws.amazon.com/secrets-manager/pricing/).

### Source archive recommendation

The inspected baseline is `main` at `c3052ec1b1c9ac7538d16c3496a4c6d995d63240`, with 18 modified tracked files and 47 untracked files before this handoff update. The index is empty. A plain `git archive HEAD` would omit the working changes. For a source backup, save the baseline SHA, a binary-capable tracked patch from `git diff --binary HEAD`, and an explicit reviewed copy of the untracked source, tests, scripts, templates, policy drafts and docs. Keep a SHA-256 manifest. Exclude ignored config.local.json, credentials, CSV datasets, target output and runtime artifacts from a source archive or future commit. The external correctness backup is separate. Stage only reviewed files when a later commit is authorized.

## Earlier milestones

The sections below preserve historical observations and drafts. Use the 2026-11-13 current handoff above for present status and pending work; older resume instructions are historical.


## Ohio Transform and same-region functional verification

Ohio Transform is Active with the original Oregon package (CodeSha256 `SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY=`), Java 21/x86_64, 512 MiB, 30 seconds, and an AWS_IAM/BUFFERED Function URL. The Oregon function was preserved.

Run `run-20261110T225817Z-1b27710f477446feb7634fefbc620f36` passed in Ohio. All three HTTP requests returned 200. One Load committed 200 rows. Query matched the CSV calculation for that run: count 200, amount count 200, sum USD 2833.27, average USD 14.1664. Client elapsed times were Transform 3968.087 ms, Load 10402.285 ms, Query 9107.795 ms, and total 28072.158 ms. This was a functional check and is excluded from formal performance comparisons. Evidence: `test-output/aurora-deploy/ohio-verification/run-20261110T225817Z-1b27710f477446feb7634fefbc620f36/verification.json`.


## Cloud functional verification and Ohio Transform preparation

Run `run-20261110T221310Z-bf0633f3eeab4dc88a6afd91c00b1f85` passed with one Load request and 200 acknowledged commits. Query matched the independent CSV calculation: count 200, amount count 200, sum USD 2833.27, average USD 14.1664. Client durations were 3564.891 ms for Transform, 10368.965 ms for Load, 1974.311 ms for Query, and 20379.791 ms overall. Evidence: `test-output/runs/run-20261110T221310Z-bf0633f3eeab4dc88a6afd91c00b1f85/verification.json`. Transform ran in Oregon and Load/Query ran in Ohio, so this run is excluded from formal performance comparisons.

Ohio Transform configuration read returned AccessDeniedException under tlq-dev; existence remains unverified. Oregon is Active on Java 21/x86_64, 512 MiB, 30 seconds, with code SHA-256 `SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY=` (base64). Use that exact artifact for Ohio. The existing global PassRole targets the same Transform execution role. Two Ohio-only IAM drafts are available in deployment/iam for administrator review. Teammate runtime, memory, timeout, and exact engine-version alignment remain unverified.


## Aurora initialization and Init cleanup completed

The operator reported `INITIALIZED / COMPLETE` and `VERIFIED / COMPLETE` from the Init function, then confirmed removal of the `InitMasterSecret` inline policy and deletion of `tcss562-sync-init`. This records operator-reported Console results. The Aurora schema and two TLS application users are ready for Load/Query deployment. The next step is to confirm or attach the reviewed `tlq-ohio-project-functions` policy to `tlq-dev`. Use the existing deployment ZIP and application execution roles. Keep the existing database and skip all Init actions.


## Infra creation confirmed by developer read-only checks

On 2026-11-10, STS verified arn:aws:iam::803964124311:user/tlq-dev using explicit tcss562-dev/us-east-2. Both exact project stacks were independently confirmed CREATE_COMPLETE. Exact cluster tcss562-sync-aurora and writer tcss562-sync-writer are available, Aurora MySQL 8.4.mysql_aurora.8.4.10 / db.t4g.large, writer in us-east-2a, one writer/no reader, PubliclyAccessible=false, encryption enabled, backup retention 7 days, deletion protection enabled. Selected VPC and two-subnet set match actual DB subnet-group metadata. RDS reported StorageType null/omitted in the selected metadata projection; this was recorded as ReportedStorageType=null, not invented as a returned value. Current template requests Aurora Standard.

Actual Outputs (host, exact master/app Secret ARNs, execution-role ARNs, DB/Lambda security-group IDs, endpoint ID, cluster/writer IDs), observed database metadata and stack IDs are synchronized into ignored deployment/aurora/config.local.json. Control-plane observed metadata does not prove JDBC/TLS, schema/users, application Secret access, or full TLQ validation. Master Secret metadata is active; no Secret content API was called. Existing human review gates remain unchanged.

Read-only evidence is test-output/aurora-deploy/infra-created-readonly.json. An exact-master-ARN temporary GetSecretValue policy draft for Init only, with Init SourceFunctionArn and Ohio conditions, is prepared locally at test-output/aurora-deploy/init-master-secret-policy.json, NOT applied. Load/Query receive no master grant. Administrator Console review of this draft is preparation only; under the existing order, apply it only for the short initialization window after the current Init package/function are ready, then revoke after verification. No database initialization, IAM modification, Lambda deployment, stack recreation, builds or tests occurred in this step.


## Consolidated lifecycle review prepared, not applied

[Complete Ohio lifecycle review](iam/lifecycle/LIFECYCLE_REVIEW.md) consolidates historical Ohio fragments into two developer policies, two administrator resource-review scopes and three resolved existing runtime policies, with full JSON, resource/role boundaries, Console-only administrator tasks, replacement order and retained-resource cleanup. Preserve browser-login/west Transform grants. Prior live denied reads remain unresolved; no new account calls, builds/tests, framework/business changes or policy application occurred. Administrator retains infrastructure/master Secret/Init/IAM lifecycle responsibility; developer retains project Load/Query only. Runtime ENI wildcard exception and unavailable exact pre-creation master ARN are explicitly documented, not hidden behind strict-isolation claims.

## Read-only supplement prepared for approval

Prepared [the 10-action supplement and Console steps](iam/AURORA_PREFLIGHT_SUPPLEMENT.md) from actual denials; no policy applied, no account request/resource creation, no repeated build/tests. Regional reads are Ohio-only, resource-capable actions use exact project/VPC ARNs, and global IAM GetRole is limited to the three exact project execution roles. Existing successful-read/login policies are preserved. Preflight remains blocked until administrator approval/application and a later retry. [The short course experiment plan](aurora/SHORT_COURSE_EXPERIMENT.md) prioritizes completing preparation first, then concentrated deployment/testing/cleanup, with hourly/actual-retention accounting rather than treating full-month charges as unavoidable. No framework or business changes.

## Latest developer-profile read-only preflight

STS confirmed arn:aws:iam::803964124311:user/tlq-dev in account 803964124311, using explicit tcss562-dev/us-east-2; no fallback. Sandbox profile visibility was resolved by running the authorized checks outside the sandbox, without reading/outputting credentials.

Confirmed by AWS reads: selected VPC is available; selected subnets are available in us-east-2a/us-east-2b with 4090/4091 free IPs, respectively; Aurora MySQL 8.4.mysql_aurora.8.4.10 is available and orderable with db.t4g.large/Aurora Standard in both AZs. One existing security group was returned, with no project-named/tagged group. Subnets have MapPublicIpOnLaunch=true; this does not override the template's PubliclyAccessible=false for the database and is not proof of a working private path.

Preflight is BLOCKED, not passed. Denied read operations: cloudformation:DescribeStacks, cloudformation:ValidateTemplate, ec2:DescribeVpcAttribute, ec2:DescribeRouteTables, ec2:DescribeNetworkAcls, ec2:DescribeVpcEndpoints, iam:GetRole, lambda:GetAccountSettings, rds:DescribeDBClusters, rds:DescribeDBInstances. DNS/routes/ACLs/endpoints/quotas/roles/effective deployment permissions and existing infra stack/cluster/writer could not be verified. Foundation CREATE_COMPLETE and its two supplied app ARNs remain user-confirmed evidence; they were not independently retrieved. No IAM changes were made. Do not infer resource absence from AccessDenied or click Submit before remaining checks/approvals.

Local validation: Maven package succeeded, 65 Java tests passed without failures/errors/skips; 25 offline deployment tests passed; Python compilation/Bash syntax and cached official CloudFormation specification checks passed. These are not real Aurora tests or AWS template/permission validation. The cached specification check covers known/required top-level properties and outputs only. Schema still has 75 LONGTEXT columns. Existing deployment ZIP does not contain the new JAR and must be freshly packaged/reviewed before future function deployment; it was not overwritten. Config keeps the two verified subnets and supplied Secret ARNs; NetworkReviewed, SchemaReviewed, EngineVersionConfirmed remain false. Compatibility does not confirm teammate engine alignment or shared schema approval.

Ignored reports: test-output/aurora-deploy/readonly-check-current.json, public-price-check-current.json and infra-parameters.review.json. No Secret value was requested. Infrastructure parameter draft has all six actual values but is not authorization to deploy.

Next approved creation, after missing reads and remaining human reviews: administrator Console, Ohio, Create stack/With new resources, upload deployment/aurora/infrastructure.template.json, name tcss562-sync-infra, enter six values from the reviewed local parameter draft, and tag Project=tcss562-sync. This creates one Aurora cluster/one db.t4g.large writer, one DB subnet group, three SGs/four SG rules, one two-AZ Secrets interface endpoint, and one RDS-managed master Secret as a service side effect. No reader/NAT/Proxy/Lambda/new VPC or foundation recreation. Review failure behavior explicitly; preserving successful resources rather than automatic rollback matches the prepared CLI and can leave billable partial resources. Stop at final review until separate creation authorization. Confirm no existing same-name infra resources first. Do not create or modify IAM through this step.

Ohio anonymous official bulk price lists were refreshed on 2026-11-09 (RDS publication 2026-10-29, VPC 2026-11-05, Secrets 2026-09-11). At 730 hours, 10 GB-month Standard storage and 1 million I/O: writer $106.58, storage $1.00, I/O $0.20, two-AZ endpoint $14.60, new master Secret $0.40 = $122.78 incremental monthly illustration. Existing two foundation app Secrets add $0.80, total $123.58 before API/data/CPU-surplus/extra backup/Lambda/log/transfer/tax charges. Rates: writer $0.146/hour; storage $0.10/GB-month; I/O $0.20/million; endpoint $0.01/AZ-hour plus first-tier $0.01/GB; Secrets $0.40/secret-month plus $0.05/10,000 API requests. No credits/free tiers are deducted. Not a guaranteed bill or spending cap. Existing Secrets already incur charges even while infra creation is blocked.


## Current Console deployment milestone

User reports that tcss562-sync-foundation in us-east-2 (Ohio) reached CREATE_COMPLETE. This is user-confirmed Console evidence, not an independent account inspection. Do not recreate the foundation stack. Administrator setup is proceeding manually through AWS Console; no administrator CLI profile is currently configured. Continue one Console operation at a time, then use the existing tcss562-dev identity for application functions.

Local config review: EngineVersion is 8.4.mysql_aurora.8.4.10, VpcId is vpc-064db30f86f55ef36, and BackupRetentionDays is 7. The user confirmed subnet-0e2f2a32aa80c0f5f (us-east-2a) and subnet-0bc4a5d74fc15d7c9 (us-east-2b) are Available in the selected VPC in Ohio Console; SubnetIds now contains exactly these two IDs. This is user-confirmed subnet metadata, not route, DNS, IP-capacity, endpoint, or connectivity verification. NetworkReviewed, SchemaReviewed, and EngineVersionConfirmed remain false; they were not changed. Infrastructure also needs the actual LoadSecretArn and QuerySecretArn from the completed foundation stack Outputs. The user subsequently supplied both application Secret ARNs from foundation Outputs; they are recorded in ignored config.local.json as LoadSecretArn and QuerySecretArn. Their format/account/region/name patterns were checked locally only; no Secret content was retrieved. DNS, routes, network ACLs and the remaining human reviews are still pending; subnet metadata confirmation does not satisfy NetworkReviewed. No infrastructure creation was requested or executed by the agent, and Aurora/Load/Query cloud validation remains pending.


## Current deployment responsibility update

Administrator-only admin.py requires an explicit approved profile and exact same-account non-root ARN. Developer deploy.py remains fixed to tcss562-dev/tlq-dev and only manages Load/Query. Writes preview locally without AWS until --execute; exact identity and review gates precede writes. The developer has no Init/Secret/RDS infrastructure authority in the current drafts. Project-only code/config updates use RevisionId, waits and fail-fast behavior. Administrator creates infrastructure with the supported managed-master-password option, temporarily grants actual master ARN access only to Init, then revokes/removes Init. Business code is unchanged. See [the authoritative order, policies and cleanup steps](aurora/README.md). The script and policy revisions remain local review artifacts; the foundation stack was subsequently created manually in Console as recorded above. Previous permission narratives are historical. Validation: 25 offline deployment tests, Python compilation, deterministic generation and policy-size checks passed; no real AWS calls were made.

## Current conclusions

Real local Oracle MySQL 8.4.9 Load/Query and complete 1K TLQ validation passed. Aurora preflight read-only checks passed, but the database is not created and Aurora/deployed Load/Query have not run.
Transform in us-west-2 passed one real 200-record AWS_IAM/BUFFERED request.
The synchronous pipeline uses no S3. Bash→local HTTP→actual handlers→real MySQL passed; cloud end-to-end and formal performance/cost experiments remain pending.

## Local evidence

- Historical build milestone: 50 Java unit/loopback HTTP tests passed. The user entered real database credentials only through hidden prompts; reports omit credentials.
- Load: mysql-integration-it-159a3602-19b7-48b9-9c54-6c0f45d67514.json, 7 passed cases. Real 200 records, duplicate pair, run_id isolation, CHECK 3819 with zero batch commits, full 998/9998 records in 5/50 batches, independent field-by-field checks.
- Query: query-mysql-it-5ae74120-0604-41b6-9c22-a1fa13f924f3.json, PASSED / COMPLETED, 9 checks. Six existing runs with five filter/group variants each (30 comparisons), empty results, derived boundaries, and HTTP event→real JDBC.
- Both successful reports are ignored under test-output/. Query run IDs match the passed Load report.
- The first Query report 8c5c1e88-32fd-4a82-9b11-e5bc80ef54b1 remains FAILED. Insufficient diagnostics prevent a precise original root-cause claim; never relabel it passed.
- Local HTTP events are not deployed Function URL validation; local MySQL is not Aurora/cloud performance evidence.
- Full chain: test-output/local-real-tlq-47f59b91-c388-4b49-8e4f-e8db1b9de4c3/verification.json, PASSED / COMPLETED. Real Bash/HTTP/handlers/MySQL, 998 records in 5 batches, 11 HTTP 200 responses, independent 75-field equality.
- count=998, amountCount=998, sum="14493.04", avg="14.5221". Client total 5004.323 ms; Bash process 5700.8199 ms. Local functional observations only; full 10K of this end-to-end form has not run.

## Implemented interfaces/rules

- Java 21; mvn clean package; target/client-sync-tlq.jar.
- TransformUrlHandler, LoadUrlHandler, QueryUrlHandler in edu.uw.tcss562.tlq.
- Preserve 75 string fields and all duplicate source rows, with no Record_ID uniqueness.
- Plain INSERT with run_id isolation and one batch transaction; return count after acknowledged commit, never retry. Stop uncertain experiments.
- Query requires run_id, bound filters, allowlisted grouping, MySQL GROUP BY/COUNT/SUM/AVG, validated-text CASE CAST to DECIMAL.
- Central QueryRules provisional-v1: missing amounts excluded from SUM/AVG, COUNT includes all matches; invalid nonempty values fail the amount query.
- AVG formats only database-aggregated SUM/valid count to avoid intermediate rounding, not detail aggregation in Java.
- See [Load](LOAD.md), [Query](QUERY.md), [contract](INTERFACE_CONTRACT_DRAFT.md), [progress](PROGRESS.md).
- Shared queries are agreed; [shared SQL/examples](SHARED_QUERY_CONTRACT.md) remain provisional for amount/null/precision/rounding. The teammate-facing [English copy](SHARED_QUERY_CONTRACT_EN.md) omits internal evidence.
- Bash entry scripts/tlq-sync.sh, signing/metrics scripts/tlq_client.py; see [client](CLIENT_SYNC.md). In-memory HTTP doubles are not cloud/Aurora evidence.
- [Real local complete chain](LOCAL_REAL_CHAIN.md) was manually run with hidden password input, distinct from those doubles.

## Remaining decisions/work

- Align amount syntax, nulls, precision/rounding, dates, character set/collation, schema, and HTTP naming; provisional is not final agreement.
- Aurora MySQL, db.t4g.large, us-east-2, independent clusters are confirmed. This version selected 8.4.mysql_aurora.8.4.10, read-only verified as Standard-orderable and entered locally; teammate version matching is pending. No PostgreSQL switch. See [Aurora](AURORA_DEPLOYMENT.md).
- Existing Transform is us-west-2. Load/Query networking, TLS, secrets, and deployment permissions require separate review/authorization.
- Always specify tcss562-dev/region and verify exact tlq-dev identity. Ohio read-only grants do not imply create rights.
- Aurora, cloud Load/Query HTTP, real disconnect-during-COMMIT ambiguity, full cloud flow, repeatable performance/cost remain unverified.
- Never automatically delete test data, rerun initialization, create resources, expand IAM, commit, or push.

Documentation reuses earlier read-only evidence without querying/changing data or applying permissions.

## Aurora deployment decisions

- Confirm teammate version alignment and differences from local 8.4.9.
- Independent provisioned clusters, single writer, no reader, Standard; confirm AZ/high-availability tradeoff.
- VPC/subnet group/SG, Lambda port access, VPC settings, and existing west-region Transform.
- Database/table names, original-text versus future typed amounts, DDL, collation, indexes, shared queries and amount rules.
- Separate administrator/application users, credentials/rotation, TLS CA trust, writer endpoint and read consistency.
- Load/Query roles, secrets/URL invocation permissions, timeout/memory/connections; read-only grants are not deploy grants.
- Backup, deletion protection/final snapshot, maintenance/upgrades, logs, budget, retention/cleanup.

Inventory found one default VPC, three subnets, one default SG, and orderable classes. No database exists; routes/ACL/DNS/TLS/Lambda connectivity are not fully verified. [Deployment evidence](AURORA_DEPLOYMENT.md) is not authorization to create.

## Reviewable next step

[Deployment review plan](AURORA_REVIEW_PLAN.md) covers resources, initialization, credentials, permissions, costs, and cleanup. Independent clusters are confirmed; teammate engine alignment remains pending.

## Local Secrets Manager support

Load/Query use the SDK default chain, configurable secret ARN, in-memory TTL/invalidation, and redacted errors, while preserving local hidden input. No reconnect/INSERT retry. See [credentials](SECRETS_CONFIGURATION.md). Only doubles/builds passed, not real Secrets/cloud integration.

## Executable deployment files prepared, not executed

[Deployment files](aurora/README.md) include administrator foundation, infrastructure without IAM writes, reviewed lifecycle policies, commands/configuration, temporary initialization handler, and candidate SQL. Engine has no template default; DB 3306 accepts only the project Lambda SG; Secrets use a billed private endpoint.
Never retry DDL or overwrite existing objects; failures report possible partial commits. Database/network/cloud permissions remain unverified.
Latest permission tightening and administrator-only residual cleanup are in [policy review](aurora/POLICY_REVIEW.md).
