# Local teammate-aligned round pipeline

The current round contract is `src/main/resources/aurora/payment_aggregates.sql`, transcribed from the teammate-provided SQL. It contains the two DDL statements followed by the overall, recipient-state, and teaching-hospital queries. The runtime reads these statements directly. SQL identifiers, types, nullability, keys, indexes, amount conversion, grouping labels, and ordering follow that source.

The new entry is `scripts/tlq-round.sh`. Its local validation mode is documented below; its implemented Ohio v2 mode uses the same existing Aurora cluster and is described in [the single upgrade checklist](aurora/OHIO_ROUND_UPGRADE_PLAN.md). Historical Ohio v2 deployment and 1K/10K/100K functional validation completed as recorded in HANDOFF.md; the new 2026-11-26 timing instrumentation is local only and has not been deployed or cloud-tested. It retains the Bash synchronous Transform HTTP -> Load HTTP -> Query HTTP architecture. There is no S3 dependency or event orchestration. The earlier `tlq-sync.sh` mode, strict `QueryRules`/`JdbcQueryService`, old Init schema, and historical manual runners remain for reproducing earlier evidence; they are not the current round contract and must not be used to initialize or benchmark this round mode. Older readiness/run instructions below are historical; use the newest HANDOFF/PROGRESS entries for current status.

## Round lifecycle

1. Acquire the fixed repository `.local-round.lock` directory. An existing lock rejects the entry before any preparation or requests.
2. Validate input and loopback endpoints and produce logical CSV batches in a new run directory. Local round mode requires `--auth none`; it cannot invoke the AWS credential provider. Ohio mode is selected only by `--prepare-url` and requires explicit IAM/profile/Ohio settings and exact identity verification.
3. Prompt for the local preparation account password without echo. Connect only to `127.0.0.1:3306/tcss562_round_it`, verify the selected database and exact `USER@127.0.0.1` account, and require the InnoDB default engine to preserve Load transactions.
4. Execute `DROP TABLE IF EXISTS` once for each of the two qualified tables, then the two teammate CREATE statements in the same database. Never drop or create a database. Preparation failure stops the round; DDL can partially commit and is never retried.
5. For each batch, synchronously invoke Transform and forward its exact response body to Load. Load appends with one transaction per batch, retaining source duplicates. `run_id` is tracing only. `source_object_key` is `INPUT_BASENAME#batch-NNNNNN`, transported in a Base64 UTF-8 `X-TLQ-Source-Object-Key-Base64` header without changing the 75-field JSON payload. The object-tracking table is created but never written by this client.
6. After every batch has a matching successful commit acknowledgement, call Query three times: overall, state, hospital. Requests use `metrics: ["count", "sum"]` and `groupBy: []`, `["state"]`, or `["hospital"]`. Results retain SQL labels `record_count`, `total_amount`, `recipientState`, and `teachingHospitalName`. Query scans the whole current table without a run filter. Numeric aggregates are serialized as decimal strings to avoid floating-point loss.
7. Save the summary before removing the lock on success. Any failed step, transport disconnect, uncertain commit, or process interruption stops the round and retains the lock. Do not retry Load or automatically clean up a failed round. Inspect its artifacts and reconcile outstanding work before manually removing the empty lock directory. Use only this single client entry against the dedicated local adapter.

## Amount semantics

The new mode executes the teammate expression verbatim: `TRIM`, the supplied SQL regular expression, `DECIMAL(30, 2)`, and `ELSE 0`. Blank and nonmatching values contribute zero while remaining in `COUNT(*)`. Extra decimal places follow MySQL CAST behavior. SUM uses `COALESCE(..., 0)`. No strict provisional-v1 rejection, amount-count field, AVG, year grouping, run filter, or additional deduplication is applied by the new query service. Database exceptions still stop the round; SQL conversion warnings are not reclassified as invalid-amount errors.

## Timing and evidence

The additive 2026-11-26 handler/handoff timing contract, raw records, statistics, clock limitations, deployment scope and a single future authorized 1K probe are documented in [TIMING.md](TIMING.md). Cloud code is unchanged and the new timing has not been cloud-tested. No SAAF integration exists in the inspected current code. Existing timing fields below retain their meanings.

New manual run artifacts default to `test-output/round-runs/<new-run-id>`. Historical reports and Git archives are not overwritten or relabeled.

- `preparationElapsedMs`: the actual DROP/CREATE preparation call, including its connection and engine check; also available as `preparation.json: ddlElapsedMs`.
- `tlqElapsedMs`: from successful preparation acknowledgement to completion of the three HTTP queries, including client orchestration and validation.
- `totalElapsedMs`: from preparation-process invocation through the final Query completion; includes password entry, local identity preflight, JVM startup, and stage transitions. Input batching happens before this interval.

The interactive local total is functional timing, not a formal benchmark. The final benchmark timing boundary still requires team agreement. Local automated tests use JDBC/preparation and HTTP doubles, plus actual Java CSV conversion. They do not establish real MySQL execution, TLS connectivity, Aurora correctness, or cloud performance.

## Local permissions

The database must already exist. Preparation needs CREATE and DROP for only `tcss562_round_it.payments_raw` and `tcss562_round_it.loaded_destination_objects`. It needs no CREATE DATABASE, ALTER, DELETE, GRANT OPTION, or administrator role. CREATE includes indexes declared in the DDL. The application adapter needs SELECT and INSERT on `payments_raw`; it needs no write privilege on `loaded_destination_objects` and no DDL privileges. Use separate preparation and application accounts where available. This document does not apply grants.

## Manual real-MySQL validation

This is local functional validation, not a formal benchmark. The local preparation and adapter are now fixed to the isolated database `tcss562_round_it`. They do not target the historical `tlq_load_it` database or the project `tcss562_sync` database. Preparation can replace only:

- `tcss562_round_it.payments_raw`
- `tcss562_round_it.loaded_destination_objects`

The local account below is the previously used `tlq_load_it@127.0.0.1`. Use an existing local administrator to create the NEW database once. `CREATE DATABASE` intentionally omits `IF NOT EXISTS`: if it already exists, stop and inspect it rather than reusing unknown data. No command in this section connects to AWS. No passwords belong in command arguments, SQL text, environment variables, or saved logs.

In an interactive PowerShell terminal at the repository root, build the updated sources:

```powershell
mvn -o package
if ($LASTEXITCODE -ne 0) { throw 'Build failed.' }
```

Open the local MySQL client with your existing administrator account; replace `LOCAL_ADMIN_USER`. `--password` prompts without echo:

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" --host=127.0.0.1 --port=3306 --user=LOCAL_ADMIN_USER --password --ssl-mode=REQUIRED
```

At the MySQL prompt, execute the database creation FIRST. If it fails, stop; do not proceed to the grants or pipeline:

```sql
CREATE DATABASE tcss562_round_it;
```

Only after successful creation, grant the existing local test account privileges on exactly the two new tables, then exit:

```sql
GRANT CREATE, DROP, SELECT, INSERT ON tcss562_round_it.payments_raw TO 'tlq_load_it'@'127.0.0.1';
GRANT CREATE, DROP, SELECT ON tcss562_round_it.loaded_destination_objects TO 'tlq_load_it'@'127.0.0.1';
EXIT;
```

These are manual local grants only. They do not create an account or alter its password. This convenience workflow uses the same existing local test account for preparation, application operations, and read-only verification; grants do not extend to the old databases. Separate existing accounts may be used by invoking the documented individual tools instead. The database inherits the server defaults, which preparation records; no unconfirmed team collation is invented.

Terminal A, interactive PowerShell:

```powershell
Set-Location 'C:\Users\Vince\projects\TCSS-562-CVS_AWS'
java -cp "target/test-classes;target/client-sync-tlq.jar" edu.uw.tcss562.tlq.LocalRoundHttpMain tlq_load_it
```

Enter the application password at the hidden prompt. Keep this terminal running. Note the printed `http://127.0.0.1:PORT` base URL. Do not press Enter to stop the adapter until validation finishes.

Terminal B, another interactive PowerShell window:

```powershell
Set-Location 'C:\Users\Vince\projects\TCSS-562-CVS_AWS'
$baseUrl = Read-Host 'Enter the loopback base URL printed by terminal A'
.\scripts\validate-round-local.ps1 -BaseUrl $baseUrl -LocalUser tlq_load_it
```

Use an interactive Windows console, not a pipeline or redirected input. Java securely prompts for the preparation password and then the read-only verification password for each workload. A missing secure console stops the workflow; never work around it by passing passwords as arguments.

The script locates `test-data/1K_RECORDS.csv` and `test-data/10K_RECORDS.csv`, falling back to the repository-root filenames. It runs the full 1K pipeline first (998 records, five batches at size 200). A fresh read-only observer then verifies every stored row's 75 fields against the CSV, all run/source tracking values, and zero object-tracker rows. It reruns the three exact teammate SELECTs through fresh connections and compares EVERY group label, record count, and decimal sum against the saved HTTP results, including empty hospital names and SQL NULL labels. This is a database-observer/reference-query comparison, not an independent second implementation of MySQL's regex/collation/CAST engine.

Only after all 1K checks return PASSED does the script run 10K (9,998 records, 50 batches), then perform the same complete verification. Failure or uncertain commit stops the script without retrying or starting the next workload. Starting 10K replaces the 1K rows in the NEW test database; the 1K reports, batch artifacts, HTTP responses, and full reference-group results remain in a separate run directory. Historical databases and reports are not changed.

Evidence is saved under a fresh `test-output/local-round-real-<unique-id>/1k/<run-id>` and `10k/<run-id>`. Each run has `summary.json`, `preparation.json`, three `responses/query-*.json` files, and a new `verification.json` with every reference group. The script prints paths to all complete response files. To display any full file without table truncation:

```powershell
Get-Content -Raw -LiteralPath 'PASTE_THE_PRINTED_QUERY_JSON_PATH'
```

The individual read-only verifier command, if needed for the current completed round before the next preparation, is:

```powershell
java -cp "target/test-classes;target/client-sync-tlq.jar" edu.uw.tcss562.tlq.LocalRoundVerifyMain INPUT_CSV RUN_DIRECTORY tlq_load_it EXPECTED_ROWS
```

It refuses to overwrite `verification.json`. Do not reverify the 1K database after starting 10K, because the current table then belongs to the 10K round.

## Details still requiring teammate confirmation

- Effective database/table charset and collation, MySQL engine/version, SQL mode (including `NO_BACKSLASH_ESCAPES`), and CAST overflow behavior. The provided DDL leaves several defaults implicit; no defaults are invented here. Local preparation records database collation, server version, and SQL mode.
- Whether the teammate Transform maps missing fields to SQL NULL or empty strings. Our CSV conversion continues preserving input strings; nullable DDL alone does not specify conversion rules.
- Whether the teammate resets both tables each round, and the ordering and transaction boundary of its object-tracking writes. Our already-agreed local lifecycle resets both and leaves the tracker empty; no event-deduplication implementation is inferred.
- Whether the teammate treats all three SELECTs as one Query invocation or three, its response serialization, and the common completion/timing boundary. The current Bash entry sends three sequential Query requests and preserves the SQL column labels.
- Whether its implementation adds retries, parallel loading, or any other behavior not shown in the SQL. This client retains acknowledged per-batch transactions and no automatic retries.

These unknowns do not change the supplied DDL or SQL. Formal comparison remains pending the shared experiment protocol.


## One authorized Ohio 100K functional validation with a real SQL reference

Prepared, NOT EXECUTED. The workload is 99998 records, 500 sequential batches of 200 (last batch 198), one Prepare and three final Query calls. Estimated cloud runtime is 81-82 minutes from the measured 10K round; allow two hours plus local reference work. This is functional validation, not a benchmark. Keep the existing business SQL, cloud packages, batch size and concurrency unchanged.

### Independent collation reference

`CloudRoundReferenceMain` opens only `127.0.0.1:3306/tcss562_round_it` with the existing local test account. It requires MySQL 8.4, InnoDB and `utf8mb4_0900_ai_ci`. On a fresh independent connection, it creates a SESSION TEMPORARY `payments_raw` using the canonical teammate DDL, loads the source CSV into that temporary table, and executes the three original queries. Persistent tables are never dropped, truncated, deleted or inserted into. The temporary table shadows any persistent table of the same name only in this connection and disappears when it closes.

The verifier asks MySQL for `WEIGHT_STRING(... COLLATE utf8mb4_0900_ai_ci)` keys for both reference labels and HTTP labels, then compares the complete group sets, COUNT and exact decimal SUM. It does not implement collation using lower(), Unicode normalization, or case folding. Null and empty labels remain distinct. Equivalent groups may return different original casing. The verifier reports missing, extra or duplicate equivalent groups, differing counts or amounts, wrong input hash, wrong batch count, or wrong stage order as failures.

The local account may need ONE additional privilege. Do not grant it in AWS. If the `check` command below reports MySQL error 1044/1142 for temporary-table creation, an existing local MySQL administrator can run the following once, using hidden password input (no new user/password):

```powershell
mysql --host=127.0.0.1 --port=3306 --user=root --password --ssl-mode=REQUIRED
```

```sql
GRANT CREATE TEMPORARY TABLES ON `tcss562_round_it`.* TO 'tlq_load_it'@'127.0.0.1';
```

Use the existing local administrator username if it differs from root. This permission creates session-scoped objects; it does not authorize deleting persistent tables. No GRANT is executed by the verifier. The precheck below must pass before the cloud round starts. Its password prompt is local and hidden; do not put a password in an argument, environment variable, report or chat.

### Login and expiry

The confirmed `tcss562-dev` profile uses `login_session` for the exact tlq-dev identity; installed CLI version is 2.39.5. The client invokes CLI credential resolution separately before EVERY HTTP request. The login provider refreshes short-lived credentials while its refresh session is valid. Never export/freeze credentials into the shell.

`python scripts/login_expiry_metadata.py` reads only allowlisted expiry metadata using a streaming reader that discards credential/token values. At 2026-11-14T06:59:31Z, the access credential expiry was 2026-11-14T07:05:05Z and the refresh field existed; no full refresh-session expiry was exposed. These facts do not prove a remaining two-hour session. Run `aws login --profile tcss562-dev --region us-east-2` interactively immediately AFTER the local reference precheck and BEFORE the round, as shown below. AWS documents automatic refresh for up to 12 hours, not a guarantee about an existing session's remaining lifetime. Reference: https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-sign-in.html

If login/refresh fails during the round, STOP and retain its lock/report. Do not repeat a Load, continue from a batch number, or rerun Prepare. Re-login only establishes credentials; it is not authorization to resume an uncertain run. Reconcile first, then separately authorize a new round. No automatic resume/retry is added.

### Complete manual operation (PowerShell from the project root)

This block is the future operation to run ONCE, not an instruction already executed by the agent. Do not wrap it in a retry loop. It checks the local reference prerequisites, reauthenticates, checks exact identity and Aurora availability, runs the existing single Bash entry, then compares all HTTP results using the independent local MySQL reference. Local password prompts occur before the cloud run and again during the final reference check.

```powershell
$ErrorActionPreference = 'Stop'
$runtimeJar = 'test-output/aurora-round-v2-validated-20261113-8b65797a/client-sync-tlq-v2.jar'
$referenceJar = 'test-output/ohio-v2-100k-reference-ready-20261113/reference-verifier.jar'
$referenceClassPath = "$referenceJar;$runtimeJar"

& java -Xmx1g -cp $referenceClassPath edu.uw.tcss562.tlq.CloudRoundReferenceMain check tlq_load_it
if ($LASTEXITCODE -ne 0) { throw 'Local reference precheck failed; do not start the cloud round.' }
if (Test-Path -LiteralPath '.local-round.lock') { throw 'Existing round lock requires reconciliation; do not remove it automatically.' }
if ((Get-FileHash -LiteralPath 'test-data/100K_RECORDS.csv' -Algorithm SHA256).Hash.ToLowerInvariant() -ne 'c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5') { throw 'Input CSV hash mismatch.' }
if ((Get-FileHash -LiteralPath $runtimeJar -Algorithm SHA256).Hash.ToLowerInvariant() -ne '62e11aebbce6004e3cc5816baed82a43c88c9a12f3d67824477040adfa38e607') { throw 'Validated runtime JAR hash mismatch.' }

& aws login --profile tcss562-dev --region us-east-2
if ($LASTEXITCODE -ne 0) { throw 'Login failed; do not start the cloud round.' }
$identityText = & aws sts get-caller-identity --profile tcss562-dev --region us-east-2 --output json
if ($LASTEXITCODE -ne 0) { throw 'Identity check failed.' }
$identity = ($identityText -join "`n") | ConvertFrom-Json
if ($identity.Account -ne '803964124311' -or $identity.Arn -ne 'arn:aws:iam::803964124311:user/tlq-dev') { throw 'Unexpected identity; stop.' }
& python scripts/login_expiry_metadata.py
if ($LASTEXITCODE -ne 0) { throw 'Login provider metadata unavailable; stop.' }
$clusterState = & aws rds describe-db-clusters --db-cluster-identifier tcss562-sync-aurora --query 'DBClusters[0].Status' --output text --profile tcss562-dev --region us-east-2
if ($LASTEXITCODE -ne 0 -or $clusterState -ne 'available') { throw 'Aurora cluster is not confirmed available; stop without starting it.' }
$writerState = & aws rds describe-db-instances --db-instance-identifier tcss562-sync-writer --query 'DBInstances[0].DBInstanceStatus' --output text --profile tcss562-dev --region us-east-2
if ($LASTEXITCODE -ne 0 -or $writerState -ne 'available') { throw 'Aurora writer is not confirmed available; stop.' }

$validationRoot = 'test-output/ohio-v2-100k-functional-' + [guid]::NewGuid().ToString()
New-Item -ItemType Directory -Path $validationRoot | Out-Null
$env:AWS_MAX_ATTEMPTS = '1'
# Keep a dedicated terminal open; do not enable shell tracing or sleep the computer.
& 'C:\Program Files\Git\bin\bash.exe' scripts/tlq-round.sh `
  --csv test-data/100K_RECORDS.csv --batch-size 200 `
  --auth aws-iam --profile tcss562-dev --region us-east-2 --timeout-seconds 60 `
  --prepare-url https://xl72e6jctn67akchdqbxy4yfyu0cxdze.lambda-url.us-east-2.on.aws/ `
  --transform-url https://ctzkgzwmo5wmvgbv3u5kao4fgq0ouqst.lambda-url.us-east-2.on.aws/ `
  --load-url https://g4q3okzlbvf6wglm7wvspvirnu0clrwz.lambda-url.us-east-2.on.aws/ `
  --query-url https://u3flfvylmu7yjjyafbnz4almmq0cemac.lambda-url.us-east-2.on.aws/ `
  --jar $runtimeJar --output-root "$validationRoot/runs" 2>&1 | Tee-Object -FilePath "$validationRoot/client.log"
if ($LASTEXITCODE -ne 0) { throw 'Cloud round stopped; preserve its lock and report. Do not retry.' }
$runs = @(Get-ChildItem -LiteralPath "$validationRoot/runs" -Directory)
if ($runs.Count -ne 1) { throw 'Unexpected run directory count; stop.' }
& java -Xmx1g -cp $referenceClassPath edu.uw.tcss562.tlq.CloudRoundReferenceMain verify test-data/100K_RECORDS.csv $runs[0].FullName tlq_load_it
if ($LASTEXITCODE -ne 0) { throw 'Independent SQL comparison failed; preserve evidence and do not repeat Prepare.' }
Write-Output "Functional validation passed. Report: $($runs[0].FullName)/reference-verification.json"
```

Require `reference-verification.json` status PASSED/COMPLETE, 99998 rows and group counts 1/56/136. `summary.json` records preparation, TLQ and total cloud timings separately; local reference loading/comparison is outside those timings. A client-only PASSED summary is insufficient to claim full 100K correctness. All old data and reports remain retained; only the approved two v2 tables are round preparation targets.
