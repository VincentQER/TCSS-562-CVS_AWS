# Timing deployment and rollback packet

## LIVE RDS recovery, deployment, single1K and cleanup PASSED - 2026-11-27 UTC

This is the CURRENT live checkpoint and supersedes older not-deployed/not-tested/paused notes below, which remain as dated history. Evidence/report test-output/rds-helper-refresh-execution-20261127-01/FINAL_REPORT.md and execution-summary.json. Run run-20261127T045927Z-38590047de734cb89b6b18853c9c3db1.

Explicit admin/client identities verified. Authorized helper Description-only update succeeded, all other code/config/permissions unchanged; new RevisionIdcdb97ad7-0a01-4c30-8c1b-b508a479955d. ONE inspectExactRecovery passed all3 fixed Secret reads; first ONE resumeExactRecovery passed schema/users/SQL grants/verified TLS. No Secret created/overwritten/rotated/deleted in this execution and no old initialize/recover replay. Historical CloudTrail now directly shows all8 helper reads succeeded and session creation04:56:40Z after Query grant04:14:58Z, with actual application VersionId/AWSCURRENT fields. This validates the refreshed path without proving every earlier internal denial mechanism.

Deployed reviewed application ZIP9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a to existing Transform/Prepare/Load/Query; all CodeSha256 lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=. Updated only approved RDS database environment for Prepare/Load/Query; roles/URLs/network unchanged. Added exact own-Secret runtime permissions and3 permanent endpoint bindings; retained all old grants. Each changed application role was followed by approved code/config refresh before validation/invocation. Future role permission additions must include this refresh gate.

Exactly ONE real1K: Prepare1, batches200/200/200/200/198, serial client concurrency1, no Load retry. Full independent CSV/Decimal comparison PASSED998/14493.04 and ALL groups1/36/1. Raw timing13 records, samples Transform5/Load5/Query3, handoff5; no missing/invalid/negative samples. Processing ms Min/Max/Avg: Transform70.935/526.462/193.083; Load540.239/7044.785/2018.290; Query359.556/6301.374/2349.626. Handoff2452/3684/2723.8ms. Round preparation-start through final Query validation66227.369ms (includes readiness/auth/Prepare); Prepare HTTP start through final Query55902.955ms; Prepare server6180.878294ms, HTTP7759.323ms; post-Prepare TLQ48005.736ms. Helper bootstrap/deployment, batching and independent verification outside round boundaries. Preserve every original field and raw record.

Actual before/after configuration matched: all4 functions512MiB/java21/x86_64/timeout30s, reserved Prepare1/Load2/Query2, Transform unreserved; do not equate these caps to observed client concurrency. RDS mysql8.4.11/db.m7g.xlarge/SingleAZ/20GiB gp3/3000IOPS/125MiBps/default.mysql8.4 in-sync/private/encrypted/available. Global SQL mode NO_ENGINE_SUBSTITUTION; JDBC STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION; utf8mb4/utf8mb4_0900_ai_ci/UTC/TLS verified. Actual readbacks saved with run. Legacy joeSettingsMatched approval flag is NOT evidence of Joe actual deployment equivalence; settings-approval-scope records joeActualDeployedParametersVerified=false/formalBenchmark=false.

Ownership-scoped cleanup PASSED: deleted only temporary helper function/inline policy/role and exact2 temporary endpoint statements; explicit function ResourceNotFound/role NoSuchEntity confirmed. Preserve3 application Secrets/versions and runtime grants, original resources/endpoint/logs, helper log group7days, old Aurora (currently available; no start/modify action by this execution), all old reports/STOPs/rollback packages/shared ENIs. All4 business functions Active/Successful; no lock or request active. No new components, repeated/larger run, SAAF or timing table. This is ONE functional/timing probe, not a formal/repeated benchmark; startup/cache effects not separated, cross-environment clock skew unmeasured, handoff includes client/HTTP/scheduling and is not pure network/SQS wait. Old Aurora timings must not be relabeled RDS.

## Prepared locally, not deployed (2026-11-26)

No AWS request, deployment, real Prepare, database operation, cloud test, commit or push was performed. The instructions below are future operations and require explicit authorization for deployment, rollback, or the single 1K round as applicable. The implementation uses **custom handler timestamps; SAAF is not integrated**.

The new artifact directory is `test-output/timing-deployment-20261126`. Preserve it and the historical artifacts. Use these exact bytes; rebuilding can change archive hashes.

| Artifact | Bytes | SHA-256 (hex) |
| --- | ---: | --- |
| `client-sync-tlq-timing.jar` | 19426959 | `2e38c6b40e2fefde4f19619a270dba607b32ebbb45f226e54c6b354d9df690e6` |
| `lambda-timing.zip` | 17673834 | `67909ac87ef815215e8a30c89e87447f736021b6716b69d23584af1c246f3668` |

Expected new Lambda `CodeSha256` (base64 ZIP digest): `Z5CayH74FSFeijDInodEf3NgIbZxa2nSNYSvHCRvNmg=`. The ZIP contains only `lib/client-sync-tlq.jar` and `rds-truststore.p12`; the embedded JAR is byte-identical to the new archived JAR. The public-certificate truststore is copied byte for byte from the validated v2 package. The ZIP is below the existing 50 MiB direct-upload budget and needs no S3 upload.

Evidence beside the artifacts:

- `build.log`, `package-provenance.json`, `sha256-manifest.json` and `compatibility-review.json`.
- `source-snapshot/`: exact POM, Java/resources and client/verifier scripts used for the packet. It is evidence, not a separate runnable project; use scripts from the repository after comparing their recorded hashes.
- `package-smoke.log`: actual packaged-JAR Transform/Load/Query with synthetic rows and injected Load/Query services, optional metadata, duplicates and signed negative latency; no real Prepare/AWS/SQL.
- `reference-precheck.json`: fresh read-only CSV/Decimal recomputation agrees with every historical 1K oracle group.
- `rollback/transform.zip`, `rollback/load.zip`, `rollback/query.zip`: preserved code-only rollback copies, verified against historical deployment digests.

## Build resolution and local validation

The previous offline build lacked resources/jar plugins and their transitive artifacts. An initial online attempt in the sandbox failed with `Permission denied: getsockopt` while resolving `maven-resources-plugin:pom:3.4.0`. The explicitly approved host-network Maven run fetched public Maven Central artifacts into `C:/Users/Vince/AppData/Local/Temp/tcss562-maven-repository` and completed the full lifecycle. No AWS credentials were resolved and no database connection was opened.

The POM now explicitly pins resources `3.4.0` and jar `3.5.0`, matching the successful lifecycle; compiler `3.13.0`, surefire `3.2.5` and shade `3.5.3` remain unchanged. Runtime dependencies were not upgraded. The final command succeeded **offline**, with 109 Java tests, zero failures/errors/skips:

```powershell
mvn -B -ntp -o '-Dmaven.repo.local=C:/Users/Vince/AppData/Local/Temp/tcss562-maven-repository' package
if ($LASTEXITCODE -ne 0) { throw 'Build failed; do not package or deploy.' }
```

Shade reports overlapping metadata/license/module-descriptor resources from dependencies. The archive review found no changed/added/removed third-party class bytes relative to the historical validated runtime JAR; service resources and packaged-JAR handler execution were checked. These warnings are not missing dependencies. A clean-cache future build requires public dependency access; no unresolved build dependency remains for this prepared packet.

## Compatibility review and exact update scope

Deploy the same new ZIP to existing Ohio `tcss562-sync-transform`, `tcss562-sync-load` and `tcss562-sync-query`. Keep existing handler names, runtime, memory/timeout, architecture, URLs, roles, environment, truststore settings and VPC configuration. Use code-only updates. Do not use the older general deployment helper, which also changes configuration/concurrency/log settings. Do not deploy Prepare, Init, infrastructure, IAM or any new component.

Compared to the historical validated v2 JAR:

- Changed classes: Transform/Load/Query handlers and Query's compiler-generated enum switch class. Added timing helper: `HandlerTiming`.
- The shared JAR also contains `AuroraV2InitHandler`, already present in working source before this preparation. It is dormant for these three handler entrypoints; no Init function is created, updated or invoked.
- `RoundPrepareUrlHandler`, `RoundDatabase`, `JdbcLoadService`, `RoundQueryService`, `CsvTransformer`, `CsvBatcher`, `PaymentSchema`, `LoadPayload`, and `MysqlConnectionFactory` classes are byte-identical. Both SQL resources and third-party classes are byte-identical. **Prepare needs no update.**
- CSV/75-string-field JSON bodies, exact body forwarding, source-object metadata, duplicate retention, SQL and commit acknowledgement are unchanged. Run ID is the round ID; batch/T1 use bounded HTTP headers, included in SigV4 signed headers. No timing values enter JDBC or business tables.
- New handlers accept legacy requests without batch/T1. The updated client accepts older responses as timing unavailable; such a round cannot be a complete timing probe. Keep clients stopped throughout rollout to prevent mixed-version measurement. Existing request/response budgets remain; batch size stays 200, serial execution and failure-stop/no-retry remain.

T1/T2 use UTC epoch milliseconds; internal elapsed measurements use monotonic clocks. Handoff includes client validation/file/process/signing work and transport/scheduling, not pure network or SQS wait. Negative samples remain signed. Cross-environment clock offset is unmeasured; this is not SAAF or Lambda billed duration. See [TIMING.md](TIMING.md) for full boundaries.

## Future deployment steps

1. Obtain explicit code-deployment authorization and exclusive client access. Stop all clients. An existing `.local-round.lock` requires reconciliation; never remove it automatically. This packet does not establish current cluster/function state. No database start or Prepare is needed merely to upload code.
2. Check local hashes and script provenance. From the repository root, initialize the following PowerShell definitions. They do not call AWS until the later blocks are deliberately run.

```powershell
$ErrorActionPreference = 'Stop'
$env:AWS_MAX_ATTEMPTS = '1'
$packet = (Resolve-Path 'test-output/timing-deployment-20261126').Path
$manifest = Get-Content -Raw -LiteralPath "$packet/sha256-manifest.json" | ConvertFrom-Json
foreach ($entry in $manifest.PSObject.Properties) {
    $path = Join-Path $packet $entry.Name
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $entry.Value.sha256) {
        throw 'Packet checksum mismatch; stop.'
    }
}
if ((Get-FileHash -LiteralPath "$packet/lambda-timing.zip" -Algorithm SHA256).Hash.ToLowerInvariant() -ne '67909ac87ef815215e8a30c89e87447f736021b6716b69d23584af1c246f3668') {
    throw 'Reviewed ZIP mismatch; stop.'
}
$newCodeHash = 'Z5CayH74FSFeijDInodEf3NgIbZxa2nSNYSvHCRvNmg='
$oldCodeHashes = @{
    transform = 'SDNwgLqTmvE6ZFikj1ot59w7tLo0Rb6NshnwPc0/BLY='
    load = 'HSguhmj80FX3OZ9rNUHgfjOyzf/yewKZoz4yNhFlMFM='
    query = 'HSguhmj80FX3OZ9rNUHgfjOyzf/yewKZoz4yNhFlMFM='
}
function Get-ReviewedFunctionState([string]$name) {
    # Projection deliberately excludes all environment values and download URLs.
    $result = & aws lambda get-function-configuration --function-name $name `
      --profile tcss562-dev --region us-east-2 --output json `
      --query '{FunctionName:FunctionName,RevisionId:RevisionId,CodeSha256:CodeSha256,State:State,LastUpdateStatus:LastUpdateStatus,Handler:Handler,Runtime:Runtime,Architectures:Architectures,MemorySize:MemorySize,Timeout:Timeout,Role:Role,VpcConfig:VpcConfig}'
    if ($LASTEXITCODE -ne 0) { throw 'Function metadata read failed; stop.' }
    return (($result -join "`n") | ConvertFrom-Json)
}
function Set-ReviewedCodeOnce([string]$stage, [string]$zip, [string]$expectedBefore, [string]$expectedAfter, [string]$receiptDir) {
    $name = "tcss562-sync-$stage"
    $before = Get-ReviewedFunctionState $name
    if ($before.CodeSha256 -ne $expectedBefore -or $before.State -ne 'Active' -or $before.LastUpdateStatus -ne 'Successful') {
        throw 'Unexpected code/state; reconcile drift before any write.'
    }
    if ($before.Handler -ne "edu.uw.tcss562.tlq.$(@{transform='TransformUrlHandler';load='LoadUrlHandler';query='QueryUrlHandler'}[$stage])::handleRequest") {
        throw 'Unexpected handler; stop.'
    }
    $before | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath "$receiptDir/$stage-before.json"
    & aws lambda update-function-code --function-name $name --zip-file "fileb://$zip" `
      --revision-id $before.RevisionId --profile tcss562-dev --region us-east-2 `
      --query '{FunctionName:FunctionName,RevisionId:RevisionId,CodeSha256:CodeSha256,State:State,LastUpdateStatus:LastUpdateStatus}' --output json
    if ($LASTEXITCODE -ne 0) { throw 'Code update failed/uncertain; stop without retry.' }
    # Waiter polls read-only status; it does not repeat the code update.
    & aws lambda wait function-updated-v2 --function-name $name --profile tcss562-dev --region us-east-2
    if ($LASTEXITCODE -ne 0) { throw 'Code update not confirmed; stop and reconcile without retry.' }
    $after = Get-ReviewedFunctionState $name
    if ($after.CodeSha256 -ne $expectedAfter -or $after.State -ne 'Active' -or $after.LastUpdateStatus -ne 'Successful') {
        throw 'Code/state verification failed; stop.'
    }
    foreach ($field in @('Handler','Runtime','Architectures','MemorySize','Timeout','Role','VpcConfig')) {
        if (($before.$field | ConvertTo-Json -Depth 12 -Compress) -ne ($after.$field | ConvertTo-Json -Depth 12 -Compress)) {
            throw 'Unexpected configuration drift; stop.'
        }
    }
    $after | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath "$receiptDir/$stage-after.json"
}
```

3. After authorization, reauthenticate if necessary with `aws login --profile tcss562-dev --region us-west-2` and check its exit code. Do not save authorization URLs or enable debug/trace. Verify exact identity before any other AWS operation:

```powershell
$identityText = & aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --output json
if ($LASTEXITCODE -ne 0) { throw 'Identity check failed; stop.' }
$identity = ($identityText -join "`n") | ConvertFrom-Json
if ($identity.Account -ne '803964124311' -or $identity.Arn -ne 'arn:aws:iam::803964124311:user/tlq-dev') { throw 'Unexpected identity; stop.' }
```

4. Read only safe metadata and verify the unqualified IAM-authenticated buffered Function URLs before changing any code. Stop on drift or denial. Do not print full Environment, retrieve Secrets, request code-download URLs, or infer existence from AccessDenied. Configuration beyond the projected fields is preserved by using only the code-update API, not claimed as a new full configuration audit.

```powershell
foreach ($stage in @('transform','load','query')) {
    $name = "tcss562-sync-$stage"
    $state = Get-ReviewedFunctionState $name
    if ($state.CodeSha256 -ne $oldCodeHashes[$stage] -or $state.State -ne 'Active' -or $state.LastUpdateStatus -ne 'Successful' -or
        $state.Runtime -ne 'java21' -or ($state.Architectures -join ',') -ne 'x86_64' -or $state.MemorySize -ne 512 -or $state.Timeout -ne 30) {
        throw 'Historical code/configuration baseline drifted; stop.'
    }
    $urlText = & aws lambda get-function-url-config --function-name $name --profile tcss562-dev --region us-east-2 `
      --query '{FunctionArn:FunctionArn,AuthType:AuthType,InvokeMode:InvokeMode}' --output json
    if ($LASTEXITCODE -ne 0) { throw 'URL metadata unavailable; stop.' }
    $urlConfig = ($urlText -join "`n") | ConvertFrom-Json
    if ($urlConfig.FunctionArn -ne "arn:aws:lambda:us-east-2:803964124311:function:$name" -or $urlConfig.AuthType -ne 'AWS_IAM' -or $urlConfig.InvokeMode -ne 'BUFFERED') {
        throw 'Unexpected URL target/auth/mode; stop without modifying it.'
    }
    if ($stage -in @('load','query')) {
        $dbName = & aws lambda get-function-configuration --function-name $name --profile tcss562-dev --region us-east-2 `
          --query 'Environment.Variables.DB_NAME' --output text
        if ($LASTEXITCODE -ne 0 -or ($dbName -join '').Trim() -ne 'tcss562_sync_v2') { throw 'Unexpected database binding; stop.' }
    }
}
```

5. After all preflight checks pass, update once, sequentially, with all clients still stopped:

```powershell
$receiptDir = 'test-output/timing-rollout-' + [guid]::NewGuid().ToString()
New-Item -ItemType Directory -Path $receiptDir | Out-Null
foreach ($stage in @('transform','load','query')) {
    Set-ReviewedCodeOnce $stage "$packet/lambda-timing.zip" $oldCodeHashes[$stage] $newCodeHash $receiptDir
}
```

6. Preserve receipts and verify all three new digests/states before allowing a separately authorized client round. No invocation is part of deployment. Stop on any failure or uncertain result; no automatic retry, rollback, permission expansion or function creation is included.

## Future explicit code rollback

1. Obtain rollback authorization, stop all clients and preserve rollout/probe evidence. Reverify exact identity and inspect all three current hashes/states. An upload accepted before a timeout may have completed: reconcile first; do not blindly repeat it or use an old RevisionId.
2. Local checksum checks above must pass. Restore only functions confirmed to hold the new code, using the appropriate `rollback/STAGE.zip`. Transform's older Transform-specific package is intentionally different from Load/Query's validated v2 package. **Do not use the pre-v2 Load/Query backups from the November 13 initial audit**; those belong to the old database contract.
3. Reuse `Set-ReviewedCodeOnce` with a NEW receipt directory and the expected-before hash set to the new digest. Example for a fully deployed three-function release (run once after review):

```powershell
$rollbackReceiptDir = 'test-output/timing-rollback-' + [guid]::NewGuid().ToString()
New-Item -ItemType Directory -Path $rollbackReceiptDir | Out-Null
foreach ($stage in @('query','load','transform')) {
    Set-ReviewedCodeOnce $stage "$packet/rollback/$stage.zip" $newCodeHash $oldCodeHashes[$stage] $rollbackReceiptDir
}
```

For a partial deployment, replace that stage list with only the reconciled, successfully updated stages in reverse order; unchanged functions require no write. A rollback write failure also stops without retry. Preserve environment/URLs/roles/DB_NAME/VPC, Prepare, SQL and data. Code rollback does not undo any committed probe records or a Prepare reset, and must not invoke Prepare/Init/cleanup.

The new client tolerates the historical handlers without timing headers and reports incomplete timing. Do not label such a run a timing benchmark. The source snapshot can restore the reviewed client files to the repository if needed; do not substitute an old Git HEAD script that predates round v2.

## One future 1K probe and independent verification

Obtain explicit authorization for exactly one round after verified deployment, with one exclusive client. Cluster/writer availability must be checked with `tcss562-dev`/`us-east-2` after the identity guard; start only under separate authorization if stopped. The old pause note does not establish current status. Keep timeout, batch size, serial operation and no-retry behavior unchanged.

First verify script hashes against `package-provenance.json: sourceSha256`, the JAR/ZIP hashes above, and run the read-only reference precheck. It recomputes groups directly from the exact source CSV with Python CSV/Decimal, then compares every label/count/sum with the hash-pinned historical independently generated oracle. It does not use Transform output, invoke SQL or call AWS. It is intentionally restricted to this exact 998-row source; it is not a replacement for MySQL collation semantics on arbitrary datasets or 100K.

```powershell
$probeRoot = 'test-output/ohio-timing-1k-' + [guid]::NewGuid().ToString()
New-Item -ItemType Directory -Path $probeRoot | Out-Null
& python scripts/verify_timing_1k.py --reference-only --report "$probeRoot/reference-precheck.json"
if ($LASTEXITCODE -ne 0) { throw 'Independent reference precheck failed; do not start.' }
if (Test-Path -LiteralPath '.local-round.lock') { throw 'Existing round lock requires reconciliation.' }
$env:AWS_MAX_ATTEMPTS = '1'
& 'C:\Program Files\Git\bin\bash.exe' scripts/tlq-round.sh `
  --csv test-data/1K_RECORDS.csv --batch-size 200 `
  --auth aws-iam --profile tcss562-dev --region us-east-2 --timeout-seconds 60 `
  --prepare-url https://xl72e6jctn67akchdqbxy4yfyu0cxdze.lambda-url.us-east-2.on.aws/ `
  --transform-url https://ctzkgzwmo5wmvgbv3u5kao4fgq0ouqst.lambda-url.us-east-2.on.aws/ `
  --load-url https://g4q3okzlbvf6wglm7wvspvirnu0clrwz.lambda-url.us-east-2.on.aws/ `
  --query-url https://u3flfvylmu7yjjyafbnz4almmq0cemac.lambda-url.us-east-2.on.aws/ `
  --jar "$packet/client-sync-tlq-timing.jar" --output-root "$probeRoot/runs"
if ($LASTEXITCODE -ne 0) { throw 'Round failed/uncertain; retain evidence/lock and do not retry.' }
$runs = @(Get-ChildItem -LiteralPath "$probeRoot/runs" -Directory)
if ($runs.Count -ne 1) { throw 'Unexpected run count; stop.' }
& python scripts/verify_timing_1k.py --run-dir $runs[0].FullName --report "$probeRoot/timing-probe-verification.json"
if ($LASTEXITCODE -ne 0) { throw 'Independent probe verification failed; preserve evidence, do not repeat Prepare.' }
```

This sends Prepare once, five serial Transform/Load pairs (200/200/200/200/198), then overall/state/hospital queries. The read-only verifier requires a complete successful round, 998 acknowledgements, all 1/36/1 groups and exact Decimal sums (total 14493.04), five/five/three processing samples, five correlated handoffs, matching raw/summary step IDs and exact signed T2-T1. Negative latency is counted and retained. Reports are created exclusively, never overwritten. Independently computed CSV references and this verifier are outside cloud round timing.

Require `timing-probe-verification.json` PASSED in addition to client PASSED and `timingComplete: true`. Retain raw `timing.jsonl`, `metrics.jsonl`, summary, preparation report, all query responses, verification and package/client provenance. Export only safe timing/provenance to teammates; existing batch/Transform artifacts contain business data. No automatic larger run or repeated probe is authorized. This one small functional timing probe is not a formal benchmark.
