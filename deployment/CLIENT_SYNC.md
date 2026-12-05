# Bash Client-Synchronous Orchestration

Local HTTP validation is not cloud end-to-end validation.
Entry point: `scripts/tlq-sync.sh`; Python standard-library helper: `scripts/tlq_client.py`.
Bash controls sequence, Java BatchMain parses/batches logical CSV records, and Python handles HTTP, in-memory SigV4, and structured metrics.
This preparation did not call AWS/connect a real database/deploy. Cloud Load/Query are not deployed.

## Execution contract

1. Create a fresh UTC+UUID run_id and output directory per run; never overwrite, resume, or reuse an old run_id.
2. Batch logical CSV records, default 200, keeping full headers; reuse BatchMain and verify original order/counts.
3. Per batch: POST CSV to Transform, save JSON, verify count/all fields against the local converter, and forward exact response bytes to Load.
4. Both stages require HTTP 200. Load must return an integer committedRecords equal to the batch size.
5. Query only after all Load acknowledgements; the helper independently checks the manifest and successful Load metrics, in addition to Bash ordering.
6. Stop immediately on failure; disable redirects and all automatic HTTP POST retries, especially Load.
7. After a Load request is sent, timeout, disconnect, non-200, malformed response, or count mismatch becomes UNKNOWN_STOP_RUN. Do not claim rollback, resend, or continue Query.
8. Query must return matching runId and a results array. Check requested metrics; for unfiltered count requests, grouped counts must sum to the source count.
9. 200 is a record limit, not a byte guarantee. On a size error, stop and start a new run with adjusted batches, never alter a running batch sequence.

## Windows Git Bash

Requires existing Bash, Python 3.10+ standard library, and Java 21; no jq/curl/boto3/additional Python packages.
Java/Python must be discoverable. Select existing executables if PATH requires it:

```bash
export TLQ_PYTHON='C:/Python314/python.exe'
export TLQ_JAVA='C:/Program Files/Eclipse Adoptium/jdk-21.0.13.9-hotspot/bin/java.exe'
```

These paths are not credentials. Never add access keys to commands. Default JAR: target/client-sync-tlq.jar; build first using mvn clean package.
cygpath normalizes filesystem arguments and handles spaces; .gitattributes requires LF for .sh.
The helper also emits LF batch TSV so Windows Python CRLF is not parsed as part of Bash filenames.
No chmod is required when invoking `bash scripts/tlq-sync.sh ...`.

## Local HTTP automated tests (no AWS/real database)

Run from the repository root:

```bash
python -m unittest discover -s scripts/tests -v
```

Use TLQ_PYTHON if Python is not on PATH; tests select Java through TLQ_JAVA.
Tests start/stop a temporary 127.0.0.1 server, not a system service.
Run real Bash, Java batching/conversion; Load/Query HTTP responses come from an in-memory double, not MySQL.
The 401-record, 75-column input contains deliberate Chinese UTF-8 values, commas, quotes, embedded newlines, and duplicates; defaults to 200/200/1.
Success checks exact Transform→Load bytes before final Query, configurable sizes, and distinct run IDs.
Failure cases: Transform HTTP/count/content; Load HTTP/count/post-commit disconnect/307; Query HTTP/runId/count; non-loopback unsigned URLs.
Every failure must stop without retries or early Query and preserve a failed summary.
Signing/root safeguards use synthetic in-memory credentials and stub AWS commands, never AWS.

Example connection to an already available compatible local service; no automatic backend startup or schema creation:

```bash
bash scripts/tlq-sync.sh \
  --csv 'C:/path/to/1K_RECORDS.csv' \
  --transform-url 'http://127.0.0.1:8080/transform' \
  --load-url 'http://127.0.0.1:8080/load' \
  --query-url 'http://127.0.0.1:8080/query' \
  --query-file 'C:/path/to/query.json' \
  --auth none --batch-size 200
```

none permits only http://127.0.0.1, localhost, or IPv6 loopback, never external unsigned endpoints.
Default auth is aws-iam, with no silent fallback to none.

## AWS_IAM configuration (instructions only)

Explicit --profile/--region, with --transform-region/--load-region/--query-region overrides.
Every CLI call passes profile and region. Inherited static keys, default profiles, and role environment settings are not implicit fallbacks.
For each signed request, verify STS is not root, then obtain temporary credentials including SessionToken from the same profile/region.
Use the previously validated Transform SigV4 method: lambda service, body SHA256, UTC date, session token; additionally sign X-TLQ-Run-Id.
Credentials exist only in Python memory and request headers, never Bash, arguments, files, logs, or stdout.
CLI manages its own existing login cache; the script does not export new credential files, log in automatically, or expand permissions.
Never record authorization headers, session tokens, or complete CLI/HTTP exceptions.
AWS_IAM URLs must be HTTPS Lambda Function URLs in the signing region, without userinfo, query strings, or fragments.

After all endpoints are ready and separately authorized:

```bash
bash scripts/tlq-sync.sh \
  --csv 'test-data/1K_RECORDS.csv' \
  --transform-url "$TRANSFORM_URL" --load-url "$LOAD_URL" --query-url "$QUERY_URL" \
  --profile tcss562-dev --region us-east-2 --transform-region us-west-2 \
  --query-file 'query.json' --batch-size 200
```

Load/Query us-east-2 here is a configurable example, not network/permission verification. Historical preparation permissions covered only Transform; later deployment permissions need separate approval.
Profile login, required invocation permissions, unexpired credentials, and network access require real validation, never root fallback.

## Query and other settings

Example query.json:

```json
{"filters":{"year":"2018"},"groupBy":["state"],"metrics":["count","sum","avg"]}
```

Without --query-file, default to no filters/grouping and metrics count/sum/avg; reject invalid fields before HTTP.
For count requests record matchedRecords; for amount-only requests record groupCount without inventing detail counts.
--output-root defaults to ignored test-output/runs, with a new subdirectory per run.
--jar selects the JAR; TLQ_JAVA/TLQ_PYTHON select executables. --timeout-seconds defaults to 60, positive and at most 3600.
Every HTTP operation has one attempt, even on timeout.

## Per-run output and timing

- run.json: run_id, start, nonsensitive configuration/state, no credentials.
- batches/: CSV batches, local JSON references, manifest.json.
- responses/: raw Transform JSON, Load acknowledgements, Query output; error responses within byte budget are retained.
- query-request.json: query parameters without credentials.
- metrics.jsonl: STARTED/FINISHED events linked by stepId.
- summary.json: PASSED/FAILED, exit code, total time, acknowledged commits, successful batches, failed/unfinished steps.

HTTP metrics include httpStatus (null without response), request/response bytes, expected/actual count or committedRecords; Query includes group count and available matched counts.
elapsedMs covers the helper's complete step; authElapsedMs is STS/credential/signing overhead; httpElapsedMs covers HTTP round-trip/response read; validationElapsedMs covers successful-content checks.
Failed steps retain elapsedMs without fabricating unexecuted substage timings.
totalElapsedMs starts after allocating the run output directory and includes validation, batching, program startup, auth, HTTP, checks, and Bash gaps.
It is not Lambda Duration and includes no CloudWatch queries. Do not confuse timing scopes.

Per-request credential/identity checks add AWS auth overhead, measured separately; auth none timing is not cloud timing.
EXIT/INT/TERM make a best-effort failed summary. SIGKILL/power loss cannot guarantee final writes; RUNNING/unfinished Load means incomplete/uncertain and must not resume.
Argument syntax errors before initialization, unavailable Python, or unwritable output may prevent report creation; exit nonzero without sending requests.

## Validation boundaries

Passing local HTTP ordering/forwarding/fail-stop tests does not validate Aurora, cloud Load/Query, complete IAM flow, or formal performance/cost experiments.
Keep real MySQL integration reports separate. This preparation deleted no data, created/deployed nothing, and made no commit/push.
For actual handlers and MySQL, use the separate [real local chain entry point](LOCAL_REAL_CHAIN.md), started after hidden password input. Its evidence is distinct from the in-memory double.
