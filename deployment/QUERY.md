# Local Query Implementation (Not Deployed; Provisional Rules)

## Status

Implemented JdbcQueryService, QueryUrlHandler, QueryRequest, and QueryRules.
Preserve the original 75-field JSON, table, and existing data; no additional amount column, backfill, deployment, or AWS call.
Historical clean-build milestone: 48 unit tests passed (14 Query, 3 diagnostics, 31 existing).
The user's real MySQL Query report query-mysql-it-5ae74120-0604-41b6-9c22-a1fa13f924f3.json is PASSED / COMPLETED with 9 checks.
Keep the first query-mysql-it-8c5c1e88-32fd-4a82-9b11-e5bc80ef54b1.json FAILED; never overwrite history. Unit and real SQL evidence are separate.

## Centralized provisional-v1 rules

Authorized provisional behavior, mainly in QueryRules.java, still requiring teammate alignment:

- Require nonblank X-TLQ-Run-Id without trimming.
- Read totalAmountOfPaymentUsdollars as text, preserving original content.
- Permit minus but not plus, exponents, commas, currency symbols, whitespace, trailing characters, or non-ASCII digits.
- Require 1–18 integer digits and optionally 1–2 fractional digits. Leading zeros count toward the limit; reject .1 and 1.
- Validate before explicit CAST to DECIMAL(20,2), never validate by casting first. No truncation or per-record rounding.
- SQL NULL and zero-byte strings mean missing. Spaces are invalid. Use OCTET_LENGTH rather than collation-dependent empty-string comparison.
- COUNT includes every matching row and duplicate. SUM/AVG exclude missing amounts; amountCount is the valid-amount denominator.
- With SUM/AVG requested, any invalid matching amount fails the whole request with 422 / INVALID_AMOUNT, no partial groups.
- Count-only requests do not validate amounts.
- SUM remains exact and returns a two-decimal string, without casting the aggregate back to the per-record DECIMAL(20,2).
- MySQL performs GROUP BY/COUNT/SUM/AVG; Java never aggregates detail rows.
- AVG is formatted to four decimals HALF_UP using database-aggregated SUM/amountCount in Java to avoid double rounding from intermediate MySQL AVG precision. SQL AVG is also executed/read. This formatting, signs, widths, and other provisional rules require final shared agreement.
- With no valid amounts, sum/avg are JSON null. Ungrouped no-match returns count=0, amountCount=0, sum=null, avg=null; grouped no-match returns results=[].
- Do not normalize state/year. Bind textual comparisons and use target collation; the local fixture uses utf8mb4_0900_bin, while final shared settings need confirmation.

Classification, valid-branch CASE CAST, grouping, and invalid counts occur in one statement. Conversion safety does not depend on WHERE/AND order or CTE materialization.
An additional forbidden-character regex rejects trailing newlines that the dollar anchor alone may admit.
Fail on database warnings, SQL errors, or unverifiable results; do not rely on SQL mode to reject bad amounts.

## HTTP interface (names provisional)

Handler: `edu.uw.tcss562.tlq.QueryUrlHandler::handleRequest`, Function URL v2.0.
POST application/json with optional charset=utf-8; support isBase64Encoded and strict UTF-8.
Reuse Load connection settings with mutually exclusive local DB_USER/DB_PASSWORD or DB_SECRET_ARN. Never hardcode/print passwords; see [credential configuration](SECRETS_CONFIGURATION.md).
The factory checks the existing 75-field text InnoDB table without changing schema/permissions.

```json
{
  "filters": {"state": "WA", "year": "2018"},
  "groupBy": ["state", "year"],
  "metrics": ["count", "sum", "avg"]
}
```

filters is optional; state/year values must be strings. Empty strings can match empty source fields; reject implicit numeric year conversion.
groupBy may be absent/empty and allows only state/year without duplicates.
metrics defaults to all three; an explicit list must be nonempty, unique, and limited to count/sum/avg.
Reject unknown keys, client SQL/expressions/custom sort. Obtain run_id from the header; the body cannot override it.

Success: 200, `{"runId":"...","rulesVersion":"provisional-v1","results":[...]}`.
Each group contains selected keys/metrics; amount requests also include amountCount. Example:

```json
{"state":"WA","count":3,"amountCount":2,"sum":"30.00","avg":"15.0000"}
```

400: request/encoding/allowlist; 405: non-POST; 415: unsupported media type/charset; 422: invalid amount; 500: redacted database/internal failure.
Application limits: 64 KiB decoded request, 10,000 groups, 5 MiB complete response wrapper. Return 413 rather than truncating statistics.
These limits/names are adjustable application choices, not AWS quotas or a final shared contract.

## Real MySQL read-only validation (user completed successfully)

Reuse the successful Load report/existing run_id values. Do not create database/table/user or INSERT/UPDATE/DELETE.
Tests read the latest PASSED test-output/mysql-integration-it-*.json and independently compute CSV references in test code. Java reference calculations are expectations only; production aggregates in MySQL.
Run in Git Bash at repository root; this milestone was already built:

```bash
winpty java -cp 'target/test-classes;target/client-sync-tlq.jar' edu.uw.tcss562.tlq.MysqlQueryIntegrationMain
```

If java is unavailable on PATH, use `"C:/Program Files/Eclipse Adoptium/jdk-21.0.13.9-hotspot/bin/java.exe"`.
Enter the tlq_load_it password only at the hidden prompt, not arguments/environment/pipes/files. Exit without a secure console; no root/default/other-account fallback.
Target: MySQL 8.4.9, 127.0.0.1:3306/tlq_load_it, TLS REQUIRED, existing project user with SELECT.
Six loaded runs cover ungrouped, state/year/combined grouping and state/year filtering: 30 SQL comparisons.
Additional checks: empty run, read-only derived invalid/boundary CASE CAST, and local HTTP event→real JDBC without starting a server.
Boundary values are SELECT UNION ALL parameters, not inserted fixtures; reuse production classification/conversion.
Whole-request HTTP 422 for invalid nonempty data is unit-tested, not proven against dirty rows in a real table.
Success prints ALL READ-ONLY MYSQL QUERY TESTS PASSED and writes ignored test-output/query-mysql-it-*.json.
Reports exclude passwords, raw JDBC errors, detail values, and signatures. Stop on failure without modifying data.
Aurora, cloud HTTP, and performance/cost comparisons remain unverified.

## Safe diagnostics

The first failure report had only QUERY_INTEGRATION_FAILED and empty checks; it cannot distinguish authentication, console, or database-preflight failures.
The newer runner records step, diagnostic.category, exceptionType, and available SQLState/numeric error code.
Never output raw exception messages, passwords, configuration objects, SQL-bound values, or stacks. HTTP errors remain redacted.

| Diagnostic | Action |
| --- | --- |
| NO_SECURE_CONSOLE / SECURE_CONSOLE | Use Git Bash winpty or native PowerShell/Windows Terminal; never pipe passwords |
| PASSWORD_CANCELLED_OR_EMPTY | Restart manually and use the hidden project-user password prompt, not root |
| AUTHENTICATION_FAILED, 1045 or SQLState 28xxx | Manually check mysql.exe --no-defaults --no-login-paths --protocol=TCP --host=127.0.0.1 --port=3306 --ssl-mode=REQUIRED --user=tlq_load_it -p --database=tlq_load_it; do not change passwords automatically |
| AUTHORIZATION_FAILED, 1044/1142/1227 | Read-only SHOW GRANTS; report missing actions without granting more |
| CONNECTION_OR_TLS_FAILED, SQLState 08xxx | Check service, local port 3306, and TLS; do not start services or disable TLS automatically |
| DATABASE_IDENTITY_MISMATCH / DATABASE_VERSION_MISMATCH | Stop and verify account/database/version; never bypass guards |
| LOCAL_FILE_ERROR / NO_PASSED_LOAD_REPORT | Run from repository root and check CSV/passed-Load report locations |
| DATABASE_ERROR, EXECUTE_AGGREGATE | Use SQLState/numeric code/queryIndex to locate failure, never raw driver messages |

The newer complete report establishes local Query success. It neither changes the first report to PASSED nor proves its original root cause.
Report review changed no amount rules, data, or original reports. Aurora/deployed Load/Query and performance/cost remain unverified.
