# Local Load Implementation (Not Deployed)

## Business rules still pending

- Empty strings, spaces, JSON null, missing fields, and trimming.
- Date formats and invalid-date handling after strict calendar validation; preserve sample month/day widths.
- Amount precision/scale, signs, separators, invalid/overflow handling.
- Field lengths, final character set/collation, year/payment-count column types.
- Query SUM/AVG precision, rounding, and null semantics.
- Final header/response names, run_id length/lifecycle, primary key, and source tracking.

The implementation does not decide these conversions: use setString for all 75 values, including empty strings and apparently invalid dates/amounts.
Do not turn empty strings into SQL NULL, trim, parse, normalize, or round.
Validate the existing Transform shape: exactly 75 known string fields. Reject missing/extra/null/non-string fields, duplicate JSON keys, or trailing JSON. Structural validity is not business date/amount validation.

## HTTP interface (names provisional)

- Handler: `edu.uw.tcss562.tlq.LoadUrlHandler::handleRequest`; Function URL payload v2.0.
- POST, Content-Type: application/json, optional charset=utf-8.
- Required nonblank `X-TLQ-Run-Id`, bound unchanged to run_id; business format/length are not enforced.
- Existing 75-field JSON array; support isBase64Encoded and strict decoded UTF-8.
- Decoded request limit: 1 MiB application limit, not AWS quota; return 413 above it. 200 records is not a universal byte guarantee.
- Success: 200, `{"committedRecords":200}`, only after COMMIT acknowledgement. Empty input returns 0 without connecting; default handler still validates configuration.
- 400: event/JSON/shape/encoding/run_id; 405: method; 415: type/charset.
- 500 / LOAD_NOT_COMMITTED: no write or confirmed rollback; no successful count.
- 500 / COMMIT_OUTCOME_UNKNOWN: failed COMMIT or unconfirmed rollback. Later successful rollback does not prove COMMIT never occurred.
- 500 / LOAD_UNAVAILABLE: configuration/internal failure, without raw driver errors, connection details, values, or passwords.
- Errors contain `retryable:false`. Never automatically retry; stop uncertain runs without later batches or a formal Query result.

## JDBC and schema prerequisites

Use MySQL Connector/J 8.4.0. Compatibility with the selected Aurora engine has not been tested against Aurora.
Use one parameterized batch INSERT into the configured table, with run_id followed by the 75 camelCase fields in PaymentSchema.JSON_FIELDS.
The server-configured table must be a single validated SQL identifier. Bind all values and run_id.

Require an existing InnoDB text staging table with textual run_id and all 75 business columns, avoiding implicit date/amount conversion.
The factory checks JDBC column types and InnoDB read-only; it never creates/changes tables.
Permit duplicate business records; no deduplication uniqueness on Record_ID or business fields. Additional columns must have defaults or be generated.
Final typed schema, lengths, primary key, collation, and indexes require agreement. The current Aurora candidate is separately documented.
See [local MySQL setup](mysql-local/README.md) for the independent fixture. The user already initialized and validated it; do not rerun initialization.
Real MySQL must still establish strict mode, constraints, lengths, and trigger behavior; type checks alone cannot prove absence of server conversions/side effects.
Any SQLWarning rolls back the batch rather than accepting silent truncation/conversion.

Each nonempty request opens one connection, disables autocommit, executes the batch, and commits; write errors roll back without retry.
SUCCESS_NO_INFO is accepted; failed counts/count-length mismatches roll back. Return counts only after acknowledged commit.
A close error after acknowledged commit must not convert success into failure and induce duplicate loading.
No load_batches, hashes, UPSERT, or retry idempotency; duplicate requests can insert again.

## Environment configuration (no real values)

Required connection settings: DB_HOST, DB_NAME, DB_TABLE. Choose mutually exclusive local DB_USER/DB_PASSWORD or DB_SECRET_ARN with no fallback. See [credentials/cache/failures](SECRETS_CONFIGURATION.md).
Optional DB_PORT=3306 and DB_SSL_MODE=VERIFY_IDENTITY. Accepted SSL modes: VERIFY_IDENTITY, VERIFY_CA, REQUIRED, DISABLED; DISABLED is only for explicitly selected local validation.
Single-host connection, autoReconnect=false, autoReconnectForPools=false, continueBatchOnError=false; no reconnect/retry.
Connect timeout 5 seconds, socket timeout 20 seconds; coordinate future Lambda/client timeouts.
UTF-8 transport does not finalize database character set/collation.
Pass passwords only in in-memory JDBC Properties, never URL, SQL text, logs, HTTP errors, or toString.
Local password mode does not activate the AWS chain or dump environment values. Real tests use hidden user input. Secret mode uses the SDK default chain; doubles do not read credentials or call AWS.

## Validation boundaries

JDBC doubles test parameter binding, duplicates, commit/rollback, uncertain commits, close failure, and no retries.
HTTP tests inject a Loader double for plain/Base64 requests, validation/status, and redaction without network traffic.
Connection tests use dummy settings without MySQL. Existing Transform/batching tests remain.
The user passed real local MySQL validation, session it-159a3602-19b7-48b9-9c54-6c0f45d67514.
MySQL 8.4.9 / Connector/J 8.4.0: real 200-record batch, duplicate pair, run_id isolation, CHECK-induced full rollback, and complete 998/9998 loads with field-by-field comparisons.
Every case uses a new run_id and an independent observer connection; reports were reviewed. See [progress](PROGRESS.md).
Aurora, deployed Load HTTP, network-failure commit ambiguity, and cloud performance remain unverified.

Build: `mvn clean package`. This implementation/testing milestone created no AWS resources or deployment.
Historical build: 31 unit tests passed (16 Load/JDBC/configuration and 15 existing conversion/batching/Transform tests). The real local report has 7 passing cases, including separate isolation A/B cases. Do not confuse unit and integration evidence.
