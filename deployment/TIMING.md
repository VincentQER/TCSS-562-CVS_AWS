# Synchronous TLQ timing contract

## LIVE RDS recovery, deployment, single1K and cleanup PASSED - 2026-11-27 UTC

This is the CURRENT live checkpoint and supersedes older not-deployed/not-tested/paused notes below, which remain as dated history. Evidence/report test-output/rds-helper-refresh-execution-20261127-01/FINAL_REPORT.md and execution-summary.json. Run run-20261127T045927Z-38590047de734cb89b6b18853c9c3db1.

Explicit admin/client identities verified. Authorized helper Description-only update succeeded, all other code/config/permissions unchanged; new RevisionIdcdb97ad7-0a01-4c30-8c1b-b508a479955d. ONE inspectExactRecovery passed all3 fixed Secret reads; first ONE resumeExactRecovery passed schema/users/SQL grants/verified TLS. No Secret created/overwritten/rotated/deleted in this execution and no old initialize/recover replay. Historical CloudTrail now directly shows all8 helper reads succeeded and session creation04:56:40Z after Query grant04:14:58Z, with actual application VersionId/AWSCURRENT fields. This validates the refreshed path without proving every earlier internal denial mechanism.

Deployed reviewed application ZIP9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a to existing Transform/Prepare/Load/Query; all CodeSha256 lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=. Updated only approved RDS database environment for Prepare/Load/Query; roles/URLs/network unchanged. Added exact own-Secret runtime permissions and3 permanent endpoint bindings; retained all old grants. Each changed application role was followed by approved code/config refresh before validation/invocation. Future role permission additions must include this refresh gate.

Exactly ONE real1K: Prepare1, batches200/200/200/200/198, serial client concurrency1, no Load retry. Full independent CSV/Decimal comparison PASSED998/14493.04 and ALL groups1/36/1. Raw timing13 records, samples Transform5/Load5/Query3, handoff5; no missing/invalid/negative samples. Processing ms Min/Max/Avg: Transform70.935/526.462/193.083; Load540.239/7044.785/2018.290; Query359.556/6301.374/2349.626. Handoff2452/3684/2723.8ms. Round preparation-start through final Query validation66227.369ms (includes readiness/auth/Prepare); Prepare HTTP start through final Query55902.955ms; Prepare server6180.878294ms, HTTP7759.323ms; post-Prepare TLQ48005.736ms. Helper bootstrap/deployment, batching and independent verification outside round boundaries. Preserve every original field and raw record.

Actual before/after configuration matched: all4 functions512MiB/java21/x86_64/timeout30s, reserved Prepare1/Load2/Query2, Transform unreserved; do not equate these caps to observed client concurrency. RDS mysql8.4.11/db.m7g.xlarge/SingleAZ/20GiB gp3/3000IOPS/125MiBps/default.mysql8.4 in-sync/private/encrypted/available. Global SQL mode NO_ENGINE_SUBSTITUTION; JDBC STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION; utf8mb4/utf8mb4_0900_ai_ci/UTC/TLS verified. Actual readbacks saved with run. Legacy joeSettingsMatched approval flag is NOT evidence of Joe actual deployment equivalence; settings-approval-scope records joeActualDeployedParametersVerified=false/formalBenchmark=false.

Ownership-scoped cleanup PASSED: deleted only temporary helper function/inline policy/role and exact2 temporary endpoint statements; explicit function ResourceNotFound/role NoSuchEntity confirmed. Preserve3 application Secrets/versions and runtime grants, original resources/endpoint/logs, helper log group7days, old Aurora (currently available; no start/modify action by this execution), all old reports/STOPs/rollback packages/shared ENIs. All4 business functions Active/Successful; no lock or request active. No new components, repeated/larger run, SAAF or timing table. This is ONE functional/timing probe, not a formal/repeated benchmark; startup/cache effects not separated, cross-environment clock skew unmeasured, handoff includes client/HTTP/scheduling and is not pure network/SQS wait. Old Aurora timings must not be relabeled RDS.

## Latest teammate clarification - 2026-11-27

Joe reports that the CURRENT implementation uses per-invocation startTime. Treat this as teammate-reported current behavior; do not attribute the initializationTime subtraction found in commit98fa19f6891160155fa57fccaa1cfbedf714d2a3 to the current deployment. The source audit below remains evidence ONLY for that pinned commit. Likewise its runtime-versus-metric-INSERT ordering is not proof of unchanged ordering in a newer deployed recorder without that version's evidence. This clarification does not block our restoration or1K; the present cloud STOP is our actual DescribeSecret authorization failure for the absent Query name, unrelated to SAAF. No SAAF or timing table is introduced.

## Joe SAAF source measurement audit - 2026-11-27

Reference only; no SAAF dependency or timing table added. Read-only GitHub source at the previously pinned commit98fa19f6891160155fa57fccaa1cfbedf714d2a3 was inspected, including S3/SQS Inspector, SaafInvocationRecorder, SaafInvocationRepository, DispatcherHandler, LoadHandler and PaymentQueryHandler. Saved source/hash manifest: test-output/joe-saaf-reference-98fa19f6891160155fa57fccaa1cfbedf714d2a3. This is SOURCE evidence, not proof of the code/schema/memory used for the teammate5M deployment. The separately named5M markdown reports and newly shared attachments were not accessible as files in this workspace/session; do not substitute this pinned source for unobserved latest attachments.

| Measurement | Our synchronous implementation | Joe pinned S3/SQS source |
| --- | --- | --- |
| Start | First handler statement captures System.currentTimeMillis; separate nanoTime immediately follows. Entry is UTC epoch milliseconds | A new Inspector at handler entry sets instance startTime using System.currentTimeMillis (Inspector.java63). Recorder maps it to start_time using Instant.ofEpochMilli and an explicit UTC Calendar; proposed/runtime schema is DATETIME(3), not a raw epoch integer |
| Runtime | handlerProcessingMs uses nanoTime subtraction divided by1,000,000; recorded after response construction/checks before return | finish() calls addTimeStamp(runtime), which uses currentTimeMillis minus instance startTime (Inspector.java583-585,611-614). Signed wall-clock milliseconds, stored as BIGINT. Not a monotonic timer |
| End | No independently sampled UTC end_time is stored for Load/Query. Transform T1 is a separate epoch-ms sample immediately before return; do not relabel entryEpoch+processing duration as a directly observed end timestamp | finish() records endTime via a separate currentTimeMillis call after sampling runtime. Converted to UTC DATETIME(3) by the repository. runtime can differ slightly from endTime-startTime because samples are separate |
| Handoff | T2 at Load entry minus the matching batch's Transform T1; run/batch IDs checked. Includes response/client/request path and unknown cross-environment clock offset | Dispatcher samples sqsSentAtMs immediately before sendMessage, after serialization (DispatcherHandler214). Load subtracts it from Inspector initializationTime, not startTime (LoadHandler94-110). Inspector initializationTime is static, sampled once when the class loads (Inspector28), reused across warm invocations. This is not the same per-invocation T2 and can yield misleading/negative values on reuse; no claim of comparable pure queue waiting time |

The SQL metrics INSERT is EXCLUDED from Joe's reported runtime in this commit: SaafInvocationRecorder28 first calls inspector.finish(), then logs the metrics, then calls repository.record at39; SaafInvocationRepository36 opens a new database connection and executes INSERT at78. Thus metric logging/string formatting, metrics connection/INSERT/close and subsequent error handling occur after reported runtime/endTime. They still execute synchronously before handler return, can add billed/wall time and database load, and may affect other invocations. Logs and work inside processRequest, plus any SAAF collection invoked there, are within runtime. Do not infer from the runtime field name that it includes all instrumentation cost.

Our client JSONL writes are outside the completed server handler timer; they can fall inside the Transform-to-Load handoff and preparation-through-final-Query round interval. There is no metrics SQL INSERT. Both timing approaches have uncalibrated instrumentation overhead; neither reported handler runtime equals billed duration, pure SQL duration or a common end-to-end boundary.

Joe's pinned table stores one row per aws_request_id, not one row per payment or necessarily one per message. In Load's message loop, sqsLatencyMs is a single Inspector attribute overwritten for each message; the final invocation record can represent the last message's value. The persisted schema has no run/batch correlation columns equivalent to ours. Query totalPipelineTimeMs is computed from Query endTime minus the latest Dispatcher start_time no later than Query start, selected by function/time; concurrent rounds require additional association evidence. It excludes Query's subsequent metric insertion. Our preparation-through-final-Query interval includes one separate Prepare and client orchestration, so do not directly label these two totals equivalent.

Before formal comparison, obtain the actual deployed Inspector/recorder/repository versions and SHOW CREATE TABLE saaf_invocations, timestamp rendering/SQL aggregation expressions, row counts/missing/negative handling, invocation-to-round/message mapping, actual Lambda memory/code revisions/batches/concurrency and RDS parameter readbacks for that5M round. DATETIME values require the documented UTC convention and precision; SQL date subtraction is not automatically epoch-ms subtraction. Stored recorded_at defaults to server CURRENT_TIMESTAMP and is a persistence timestamp, not measured endTime. Do not promote report/config defaults to verified per-round memory. Secret recovery remains the priority and real RDS1K remains unrun.

Source links: [Inspector](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/98fa19f6891160155fa57fccaa1cfbedf714d2a3/s3-sqs-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/saaf/Inspector.java), [recorder](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/98fa19f6891160155fa57fccaa1cfbedf714d2a3/s3-sqs-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/database/SaafInvocationRecorder.java), [repository](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/98fa19f6891160155fa57fccaa1cfbedf714d2a3/s3-sqs-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/database/SaafInvocationRepository.java).

## RDS recovery preparation and comparison export audit - 2026-11-27

No real RDS round has run. No SAAF integration or saaf_invocations table was added. The teammate reports a5M S3/SQS run; the named 5M_SUM.md and 5M_tlq_saaf_invocations.md files were not present in the workspace or accessible message attachments at this checkpoint. Their detailed boundaries/configuration have NOT been reviewed. Do not assert their documented memory is actual per-round memory, or compare old Aurora timings as RDS measurements.

Existing timing.jsonl retains per-invocation custom handler processing and correlated T1/T2. summary.json already exports Transform/Load/Query sampleCount/min/max/avg and handoff sampleCount/min/max/avg, timing coverage and the preparation-through-final-Query monotonic round duration, with Prepare separate. New file-only scripts/export_timing_comparison.py adds explicit missing/invalid handoff counts, negative counts without clamping, per-function missing/failed counts, round identity checks and source SHA256. It does not touch the runtime, database, existing application JAR or raw records. A valid 1K is expected to produce5 Transform,5 Load,3 Query samples and5 handoff samples; independent verifier rejects dropped or mismatched records and compares all correctness groups.

Export after a future accepted round:

```powershell
python scripts/export_timing_comparison.py --run-dir <saved-run-directory> --runtime-config <safe-actual-runtime-config.json> --output <new-comparison-report.json>
```

The optional configuration file is a safe metadata envelope: runId, capturedBeforeUtc, capturedAfterUtc, clientConcurrency, functions and database. functions maps transform/prepare-round/load/query to before/after readbacks containing only FunctionName, CodeSha256, RevisionId, MemorySize, Timeout, Runtime, Architectures, State, LastUpdateStatus, ReservedConcurrentExecutions. database contains before/after readbacks of DBInstanceIdentifier, Engine, EngineVersion, DBInstanceClass, AllocatedStorage, StorageType, Iops, StorageThroughput, MultiAZ, AvailabilityZone, DBParameterGroups, DBInstanceStatus. No environment, credentials, Secret values or payment fields belong in it. Record actual GetFunctionConfiguration/GetFunctionConcurrency and DescribeDBInstances readbacks with timestamps, plus batch manifest and serial client evidence. Reserved concurrency is a limit, not observed simultaneous invocation count; an absent reservation must not be represented as reserved1. Review before/after drift and shared account concurrency separately. Without this evidence the exporter explicitly marks configuration unverified and does not supply assumed memory values. RDS readiness already records the database profile and code/revision checks but does not by itself prove same-round Lambda memory/concurrency.

Our handler duration starts at handler entry and ends before return, using nanoTime; it excludes cold runtime initialization and platform response serialization. Our T1 precedes return; T2 is Load handler entry. Handoff includes runtime serialization, HTTP paths, client persistence/validation/signing and scheduling, plus unknown cross-environment clock offset. Client JSONL persistence is outside the completed function handler timer but may increase the following handoff and total round time. Timer/header construction adds small uncalibrated overhead. SAAF timer boundaries and whether SQL metric INSERT cost falls inside or outside those timers/round must be read from the teammate source and actual run evidence; do not assume equivalence. Their metric-table writes may add database load even when excluded from a reported duration. Report these differences, source/insert index differences and batch/concurrency/configuration alongside results before any formal comparison.

## Status and scope (2026-11-26)

LOCALLY BUILT AND PACKAGED; NOT DEPLOYED. The earlier build blocker is resolved; see [the concrete deployment/rollback packet](TIMING_DEPLOYMENT.md) for exact new artifact hashes, readiness evidence and future operations. AWS has not been queried or changed, no real Prepare has been invoked, and no cloud timing probe has run. Historical passing 1K/10K/100K reports remain functional correctness evidence, not measurements of this timing contract. No new AWS components, business columns, SQL, transformation rules, deduplication, retries or concurrency are introduced.

The current path is Transform -> client -> Load, sequential batches of 200, followed by three sequential Query invocations. The final batch can contain fewer rows. Prepare remains a separate operation, exactly once per authorized round. Independent correctness verification remains outside the round timing.

Files changed for this timing work (other existing working-tree changes are retained):

- Runtime: `src/main/java/edu/uw/tcss562/tlq/{HandlerTiming,TransformUrlHandler,LoadUrlHandler,QueryUrlHandler}.java`, `scripts/tlq_client.py`.
- Local tests: `src/test/java/edu/uw/tcss562/tlq/{HandlerTimingTest,TransformUrlHandlerTest,LocalHandlerHttpAdapter}.java`, `scripts/tests/test_tlq_client.py`, `scripts/tests/test_tlq_round.py`.
- Preparation support: `pom.xml`, `scripts/verify_timing_1k.py`, `scripts/tests/test_verify_timing_1k.py`, `deployment/TIMING_DEPLOYMENT.md`.
- Documentation: `deployment/TIMING.md`, `deployment/ROUND_PIPELINE.md`, `deployment/HANDOFF.md`, `deployment/PROGRESS.md`.

## Existing measurements and SAAF audit

There is no SAAF dependency in `pom.xml`, no SAAF instrumentation in the current Java handlers or Python client, and no SAAF start-time field in the inspected current implementation. Consequently no existing timestamp can be verified or reused as a SAAF start time. Do not equate Lambda platform START log time, client `startedAt`, adapter `handlerElapsedMs`, or the new handler entry timestamp with a SAAF measurement. A teammate's SAAF start time requires its exact library version/source and instrumentation location before its meaning/unit can be asserted.

Existing fields retain their meanings:

| Field | Boundary and clock |
| --- | --- |
| Step `elapsedMs` | Client helper step, including configuration/authentication, HTTP, response persistence and validation; `perf_counter_ns` |
| `authElapsedMs` | Client credential resolution and signing; monotonic |
| `httpElapsedMs` | Immediately before `opener.open` through reading/closing response; monotonic; includes service/handler time |
| `validationElapsedMs` | Client response validation; monotonic |
| Adapter `handlerElapsedMs` | Local test HTTP adapter around `handleRequest`; not previously returned by deployed handlers |
| `preparationElapsedMs` | Existing server/local preparation `ddlElapsedMs`, including connection/checks/DDL |
| `preparationRequestElapsedMs` | Prepare HTTP round trip, where applicable |
| `tlqElapsedMs` | Successful preparation acknowledgement/validation through the post-final-Query client boundary, including orchestration |
| `totalElapsedMs` (round mode) | `preparation-start` round-clock boundary before invoking preparation through `tlq-end` after final Query validation; excludes input batching and independent reference verification |

The total includes client process/stage transitions, authentication and, for interactive local preparation, password entry. It is not exactly the sum of handler durations or HTTP durations. The additive `roundPreparationThroughFinalQueryElapsedMs` equals this existing total only for a completed round; incomplete rounds use null. No original field has been silently repurposed.

## New handler measurements

`HandlerTiming` returns allowlisted HTTP response headers. Payment JSON remains the same array of 75-field string objects, forwarded byte for byte to Load. Query and Load business response bodies retain their contracts. Nothing from the timing headers is passed to JDBC or inserted into either business table.

| Header | Meaning |
| --- | --- |
| `X-TLQ-Timing-Version` | `1` |
| `X-TLQ-Run-Id` | Existing run ID, also used as the round ID; echoed for a batch |
| `X-TLQ-Batch-Id` | `batch-NNNNNN`, unique within the round |
| `X-TLQ-Handler-Entry-Epoch-Ms` | UTC epoch milliseconds at the first statement of each handler |
| `X-TLQ-Handler-Processing-Ms` | Elapsed `System.nanoTime()` from immediately after entry UTC capture through response construction, validation and budget checks, before return |
| `X-TLQ-Transform-Completed-Epoch-Ms` | T1, sampled after Transform conversion, JSON serialization and final response budget validation, immediately before returning the response map |
| `X-TLQ-Handoff-Latency-Ms` | Load entry T2 minus the forwarded T1, signed integer milliseconds |

The client sends run/batch IDs to Transform, validates the echoed IDs, saves T1 in the finished Transform metric, retrieves the unique successful matching Transform record for Load, and sends run/batch/T1 in the Load request headers. These headers are included in SigV4 canonical signed headers. Load validates optional timing metadata before invoking the loader and echoes the correlation and signed difference. Malformed supplied timing metadata is rejected before SQL. Legacy callers can omit the new metadata.

T2 is captured before event parsing, header validation, credential/connection acquisition or SQL. T1 precedes the Lambda runtime's final response-map serialization and Function URL transmission. The small instrumentation/return overhead after the timestamp remains inside the measured handoff. Handler processing excludes runtime initialization before handler entry and platform response serialization after return. It includes connection/Secret lookup and SQL where they occur inside the handler. It is not Lambda billed duration or a pure SQL duration. Returned error responses also carry processing time; abrupt runtime termination/disconnect can leave it unavailable.

`handoffLatencyMs = T2 - T1` includes response serialization/transmission, client validation and file/process transitions, credential resolution/signing before Load, Load request transmission and any service scheduling before handler entry. It is **not pure SQS waiting time and not pure network latency**. There is no SQS in this path.

Both endpoints use `System.currentTimeMillis()` (UTC Unix epoch ms); timezone settings do not alter the epoch. Internal durations use monotonic clocks, never the subtraction of UTC timestamps. Different AWS execution environments do not share one monotonic clock or a demonstrated zero-offset wall clock. Observed latency equals actual handoff plus Load-clock offset minus Transform-clock offset, with millisecond quantization and instrumentation overhead. No clock-offset bound has been measured here. Negative samples remain negative and are flagged; do not clamp, silently discard, or claim submillisecond/cross-host precision. Retain all samples when agreeing comparison conditions with the teammate.

## Interface and size review

Before instrumentation, Transform accepted decoded CSV <= 1 MiB and enforced a 5 MiB serialized response budget; Load accepted decoded JSON <= 1 MiB; Query accepted <= 64 KiB with a 5 MiB response budget. These limits remain in place. The round-mode client now refuses an oversized body before sending it, including a Transform response exceeding Load's 1 MiB input budget. Batch size is not automatically changed and oversized batches are not retried.

New metadata travels in HTTP headers, not in the CSV or payment JSON. Supplied batch IDs are limited to 64 ASCII identifier characters and correlated run IDs to 128; T1 is at most 15 decimal digits. Added metadata is below 1 KiB. Existing Base64 source-object-key metadata is unchanged. The Function URL buffered envelope is larger than the business body (including JSON escaping/Base64); the existing conservative application budgets remain essential. Transform and Query check the serialized envelope including timing headers, with a 64-byte reserve for final numeric-header length changes. No service-limit increase is assumed or requested, and these application checks do not constitute a live AWS quota check.

## Evidence and aggregation

Each fresh run retains its existing `metrics.jsonl`, `summary.json`, preparation report and response artifacts. The new `timing.jsonl` contains only round/batch/step identifiers, status, numeric timing fields and safe error codes, with one finished-attempt record per Transform/Load/Query. It contains no payment rows, credentials, passwords, authorization headers or raw HTTP headers. Existing pipeline response/batch artifacts still contain business data as before; do not include those in a timing-only teammate export.

In `summary.json`, `functionProcessingMs.transform/load/query` and `handoffLatencyMs` each have `sampleCount`, `min`, `max`, `avg`. Aggregates include only successful measured invocations; failure records remain in raw evidence. Empty populations have count zero and null statistics. Negative successful handoff samples remain in the statistics. `timingCoverage` reports finished attempts and measured counts. `timingComplete` requires a successful round and available timing for every finished TLQ invocation. Missing timing from an older deployed handler is explicitly UNAVAILABLE, never substituted with HTTP round trip or zero. A functionally PASSED round can have `timingComplete: false`; it is not a complete timing probe. STARTED-without-FINISHED attempts remain in the existing metrics and unfinished summary, not invented as measured durations.

For a 998-row 1K probe, require five Transform, five Load, three Query processing samples and five handoff samples. Share `timing.jsonl` and a sanitized summary with the teammate; retain original evidence separately. Agree input hash, SQL/engine/collation, memory/runtime, region/client location, cold/warm conditions, repetitions and matching timing boundaries before a formal comparison.

## Future deployment scope (not executed)

Stop all clients during cutover. Obtain explicit authorization to deploy code to existing Ohio `tcss562-sync-transform`, `tcss562-sync-load`, and `tcss562-sync-query`, plus explicit authorization for one subsequent 1K round. Use the exact newly archived deployment ZIP and recorded source/JAR/ZIP hashes from the linked packet, preserving all old rollback artifacts. Any later rebuild requires a fresh artifact directory, checksum review and provenance record; target classes alone are not a deployment ZIP. The earlier offline packaging blocker was resolved during the subsequent preparation: the new reviewed JAR/ZIP and per-function rollback copies are in `test-output/timing-deployment-20261126`; see [TIMING_DEPLOYMENT.md](TIMING_DEPLOYMENT.md). Historical artifacts remain unchanged.

Prepare code, tables, environment settings, roles, Secrets, Function URLs, IAM, VPC and architecture need no change. Publish the updated Python client alongside the round entry. Verify exact identity using `tcss562-dev`/`us-east-2` before any authorized AWS action. Use guarded, single-attempt code updates, verify returned code hashes and Active/Successful state, and preserve all existing configuration. Deploying code must not invoke Prepare or perform SQL. Do not use old Init or infrastructure creation paths for this update.

Historical deployment evidence: Load/Query cutover report `test-output/ohio-v2-runtime-cutover-20261113/deployment-result.json` records ZIP SHA-256 (base64) `HSguhmj80FX3OZ9rNUHgfjOyzf/yewKZoz4yNhFlMFM=` and database `tcss562_sync_v2`. The validated old JAR hash is `62e11aebbce6004e3cc5816baed82a43c88c9a12f3d67824477040adfa38e607`; Transform retained the earlier package `SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY=`. These are archived observations, not a fresh cloud-state check. The package-provenance file's original NOT_DEPLOYED label predates the later deployment report.

## One future authorized 1K cloud probe

1. Finish/review the new package and three-function cutover above. Agree exclusive client access. Check `.local-round.lock`; an existing lock requires reconciliation, never automatic deletion. Use one terminal and no concurrent round. Do not rerun the 100K wrapper.
2. Reauthenticate interactively if needed (`aws login --profile tcss562-dev --region us-west-2`). Using explicit `tcss562-dev` and `us-east-2`, verify STS account `803964124311` and exact ARN `arn:aws:iam::803964124311:user/tlq-dev`, then check cluster/writer availability. Stop on identity mismatch, access denial or unavailable resources. Starting a stopped cluster needs separate explicit authorization. The old November pause note is not current status evidence.
3. Verify `test-data/1K_RECORDS.csv` SHA-256 `1124b3cff316c6ddd778cf3cf5d0e25ef94db3d56655a2dabb90c72fb655b1e2`. Record the new deployed ZIP hashes and client/JAR/source hashes. Use the NEW rebuilt JAR below, never the historical validated JAR as evidence of updated handler code.
4. In PowerShell, after these checks and explicit round authorization, run the following ONCE. It invokes real Prepare once and replaces only the two v2 round tables. No commands in this section were run during local implementation.

```powershell
$env:AWS_MAX_ATTEMPTS = '1'
$probeRoot = 'test-output/ohio-timing-1k-' + [guid]::NewGuid().ToString()
$timingJar = 'test-output/timing-deployment-20261126/client-sync-tlq-timing.jar'
if (-not (Test-Path -LiteralPath $timingJar)) { throw 'Reviewed timing JAR is required.' }
& 'C:\Program Files\Git\bin\bash.exe' scripts/tlq-round.sh `
  --csv test-data/1K_RECORDS.csv --batch-size 200 `
  --auth aws-iam --profile tcss562-dev --region us-east-2 --timeout-seconds 60 `
  --prepare-url https://xl72e6jctn67akchdqbxy4yfyu0cxdze.lambda-url.us-east-2.on.aws/ `
  --transform-url https://ctzkgzwmo5wmvgbv3u5kao4fgq0ouqst.lambda-url.us-east-2.on.aws/ `
  --load-url https://g4q3okzlbvf6wglm7wvspvirnu0clrwz.lambda-url.us-east-2.on.aws/ `
  --query-url https://u3flfvylmu7yjjyafbnz4almmq0cemac.lambda-url.us-east-2.on.aws/ `
  --jar $timingJar --output-root "$probeRoot/runs"
if ($LASTEXITCODE -ne 0) { throw 'Probe stopped; preserve evidence/lock and reconcile. Do not retry.' }
```

5. Require client PASSED, 998 acknowledged rows, five successful Load batches, no failed/unfinished steps, three ordered queries, and complete timing counts 5/5/3 and five handoffs. Inspect negative latency flags and keep any negative samples. A count-only check is insufficient for correctness.
6. Run `python scripts/verify_timing_1k.py --run-dir RUN_DIRECTORY --report NEW_REPORT_PATH` as detailed in [the deployment packet](TIMING_DEPLOYMENT.md). It freshly recomputes the exact CSV reference and cross-checks the hash-pinned historical oracle before checking the saved cloud responses and timing. Preserve the original independent correctness check: compare **every** overall/state/hospital group label, COUNT and exact decimal SUM with the historical independent CSV/Decimal oracle in `test-output/ohio-v2-1k-functional-14a6071d-7b42-4e62-ae8d-bea6d3f9da0f/verification.json: expectedResults`, after confirming its source hash matches the exact 1K input. Map `label` to absent overall label, `recipientState`, or `teachingHospitalName`; preserve null/empty distinctions, reject duplicate/missing/extra groups and compare sums using Decimal. This frozen oracle was computed independently from source CSV, not from Transform/Load output. Expect 1/36/1 groups, total 14493.04. Save a NEW correctness report with source/oracle hashes and full comparison status; do not overwrite the historical oracle. The existing `CloudRoundReferenceMain` is hard-coded for 100K and must not be invoked as a 1K verifier.
7. Archive raw timing and summaries plus sanitized provenance separately from business data. Do not start 10K/100K, repeat Prepare, retry Load or silently recover an uncertain commit. Deployment and this small functional timing probe are still pending explicit authorization; neither is a formal benchmark.
