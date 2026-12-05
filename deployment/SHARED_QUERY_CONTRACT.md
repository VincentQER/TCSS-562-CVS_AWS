# Shared SQL and Input/Output Contract Draft for Both TLQ Pipelines

Version: `shared-query-draft-v1`, corresponding to `provisional-v1` in the current client's `QueryRules`.

**Confirmed shared decision:** both pipelines will use the same queries.

**Pending shared approval:** the amount validation, null handling, precision, rounding, and interface details below still require item-by-item agreement. They are not yet a final shared contract.

This document describes the existing reference implementation. It does not change the code, schema, data, or business rules.

## Scope and Reference Behavior

- Reference components: `JdbcQueryService`, `QueryRules`, `QueryRequest`, and `QueryUrlHandler`.
- The reference implementation has been tested with MySQL 8.4.9 and Connector/J 8.4.0. Aurora and the deployed Load/Query functions have not yet been validated. Passing those tests does not establish final agreement on the proposed rules.
- The small examples below are expected results for manual comparison between the pipelines. They are illustrative, not captured production results or additional database fixtures.
- Input remains the original JSON contract with 75 string fields. The payment amount field is `totalAmountOfPaymentUsdollars`; no typed amount field is added to the client payload.
- Source duplicates are preserved. `Record_ID` is not used for deduplication or as a unique constraint, and the SQL does not use `DISTINCT`.
- Every query must be restricted to a `run_id`. The synchronous and asynchronous experiments may use different `run_id` values, but the same business query over the same source data must produce equivalent results.

The following sections describe current reference behavior for shared review. Details marked as provisional remain subject to agreement.

## Fields, Parameters, and Query Safety

| API name | Current database column or meaning |
| --- | --- |
| `run_id` (request header `X-TLQ-Run-Id`) | `run_id`; required and must not be blank |
| `state` | `recipientState`, stored as text |
| `year` | `programYear`, stored as text; a filter value such as `"2018"` is a JSON string, not a number |
| `count` | `COUNT(*)`, including duplicate rows and rows with missing amounts |
| `sum` / `avg` | Aggregates over validated payment amounts converted to `DECIMAL` |

Allowed grouping options are no grouping, `state`, `year`, and `state` + `year`. The allowlist also accepts the requested order `year` + `state`.

Only `state` and `year` filters are allowed; either filter may be omitted. Clients must not supply SQL, table names, expressions, or custom sort orders.

The table name is configured on the server. The examples use `payments_raw`. If the other pipeline uses a different table name, it must be substituted on the server using a validated identifier.

Every `?` is a JDBC `PreparedStatement` parameter. These statements cannot be pasted unchanged into the `mysql` client as complete executable SQL.

State and year parameters use `setString`. Values are not automatically trimmed or converted to uppercase. Comparisons and ordering depend on the database collation.

The tested reference schema uses `utf8mb4_0900_bin`. The final character set, collation, and treatment of empty state/year values still need to be aligned.

## Shared SQL A: COUNT(*) Only

Current SQL without optional filters:

```sql
WITH filtered AS (
  SELECT recipientState AS `state`, programYear AS `year`,
         totalAmountOfPaymentUsdollars AS raw_amount
  FROM payments_raw
  WHERE run_id = ?
)
SELECT COUNT(*) AS row_count
FROM filtered;
```

Parameter order: `[run_id]`. A count-only query does not validate amount syntax, so an invalid amount does not prevent its row from being counted.

To add filters, append fixed predicates to the `WHERE` clause in `filtered`. Do not change the source rows or introduce implicit numeric comparisons:

```sql
WHERE run_id = ?
  AND recipientState = ?
  AND programYear = ?
```

With both filters enabled, the parameter order is `[run_id, state, year]`. If only one filter is enabled, add only that column's predicate and parameter. Omitting a filter is different from passing an empty string.

For counts grouped by state, add `state` to the `SELECT` list and append `GROUP BY state ORDER BY state`, quoting the identifier as in the SQL examples. Apply the same approach to year or both fields. Grouping columns must come only from the allowlist.

## Shared SQL B: COUNT/SUM/AVG Grouped by State and Year

The following is the current implementation's SQL with equivalent formatting. It retains amount classification and the invalid-value count rather than filtering invalid rows out:

```sql
WITH filtered AS (
  SELECT recipientState AS `state`, programYear AS `year`,
         totalAmountOfPaymentUsdollars AS raw_amount
  FROM payments_raw
  WHERE run_id = ?
),
classified AS (
  SELECT *,
    CASE
      WHEN raw_amount IS NULL OR OCTET_LENGTH(raw_amount) = 0 THEN 0
      WHEN REGEXP_LIKE(raw_amount, ?, 'c')
       AND NOT REGEXP_LIKE(raw_amount, ?, 'c') THEN 1
      ELSE 2
    END AS amount_status
  FROM filtered
),
typed AS (
  SELECT *,
    CASE WHEN amount_status = 1
         THEN CAST(raw_amount AS DECIMAL(20,2))
         ELSE NULL
    END AS amount_decimal
  FROM classified
)
SELECT `state`, `year`,
       COUNT(*) AS row_count,
       COUNT(amount_decimal) AS amount_count,
       SUM(amount_decimal) AS amount_sum,
       AVG(amount_decimal) AS amount_avg,
       COALESCE(SUM(CASE WHEN amount_status = 2 THEN 1 ELSE 0 END), 0)
         AS invalid_count
FROM typed
GROUP BY `state`, `year`
ORDER BY `state`, `year`;
```

Bind the parameters in this order:

1. `run_id`.
2. `^-?[0-9]{1,18}([.][0-9]{1,2})?$`.
3. `[^0-9.-]`.

If state and year filters are added, keep their fixed predicates in `filtered`. The parameter order becomes `[run_id, state, year, amount-validation regex, forbidden-character regex]`.

For grouping by state only, retain only `state` as the grouping column in the final `SELECT`, `GROUP BY`, and `ORDER BY`. Apply the same approach for year only.

For an ungrouped query, remove all grouping columns from the final `SELECT` and omit `GROUP BY` and `ORDER BY`. Keep the aggregate and validation expressions unchanged.

These variants are covered by the reference tests. Do not use `GROUP BY ?` or treat a bound parameter as a column identifier.

`amount_status` means: `0` = missing, `1` = valid, and `2` = invalid. The `CAST` runs only in the valid branch of the `CASE` expression. Correctness does not depend on the evaluation order of `WHERE`/`AND` conditions or on a CTE being materialized.

The second regex rejects disallowed characters such as a trailing newline. This avoids relying solely on the `$` anchor, which can otherwise allow a trailing newline.

Filtering, classification, and aggregation must occur in the same SQL statement. Do not validate in one query and then aggregate unchecked text from a different database snapshot.

## Required Result Checks and Formatting

SQL alone does not implement the complete proposed contract. The service must also apply these checks and formatting rules:

- If any result group has `invalid_count > 0`, the entire amount query fails. Do not return partial success for that group or for other groups already calculated.
- Do not replace invalid values with zero. Invalid values whose `amount_decimal` is `NULL` must not be silently treated as missing values and ignored.
- Any `SQLWarning`, conversion overflow, or other SQL error causes failure. Do not return partial results or expose the original value or JDBC exception.
- JSON `count` comes from `row_count`, and `amountCount` comes from `amount_count`. Both are integers.
- JSON `sum` is the exact decimal string from `amount_sum`, formatted with two decimal places. Do not cast the aggregate back to the per-record `DECIMAL(20,2)` type.
- MySQL calculates and returns `amount_avg`. However, the current JSON `avg` is calculated from the database's aggregated `amount_sum / amount_count`, rounded once to four decimal places using `HALF_UP`. The Java implementation uses `BigDecimal.divide` only to format each group's aggregate result; it does not retrieve detail rows and aggregate them again.
- Both pipelines must use the same final division and rounding procedure. Rounding an SQL `AVG` that already has insufficient intermediate precision can introduce double rounding and inconsistent results.
- The tested reference environment used `div_precision_increment=4`. Do not assume this setting will always be identical in both environments.
- A count-only request returns only the selected grouping keys and `count`. An amount request also returns `amountCount` and includes only the requested `sum`, `avg`, and/or `count` metrics.

## Provisional Amount and Null Rules: Pending Shared Approval

| Input | Current `provisional-v1` behavior |
| --- | --- |
| Empty string or SQL `NULL` | Missing amount; retain the row. Include it in COUNT, but exclude it from SUM/AVG. |
| `"0"`, `"0.00"` | Valid zero amount; include it in `amountCount` and the AVG denominator. |
| Spaces only, leading/trailing spaces, or a trailing newline | Invalid; do not trim. |
| `"-2.50"` | Valid negative amount. A minus sign is allowed; a plus sign is not. |
| `"00.01"` | Valid leading zeros, but all integer-part characters still count toward the 18-digit limit. |
| `"+1"`, `"1e2"`, `"1,000"`, `"$1"`, `"1x"` | Invalid. |
| `".1"`, `"1."`, `"1.234"` | Invalid. At least one integer digit is required, with at most two fractional digits. |
| More than 18 integer digits, or non-ASCII digits | Invalid, even when leading zeros make the numeric value appear to fit. |

Valid individual amounts must fit `DECIMAL(20,2)`, with a maximum absolute value of `999999999999999999.99`. Validate the digit limits before conversion. Do not truncate, clamp, or round individual amounts.

SUM may exceed the range of an individual amount, but a database aggregate overflow must still cause an explicit failure. Do not use `FLOAT` or `DOUBLE`.

The AVG denominator is `amountCount`, not `COUNT(*)`. Each retained duplicate with a valid amount contributes separately to both the sum and the denominator.

For a group in which every amount is missing, return `sum=null`, `avg=null`, and `amountCount=0`; `count` remains the actual number of rows.

An ungrouped query with no matching rows returns one result with `count=0`, `amountCount=0`, `sum=null`, and `avg=null`. A grouped query with no matching rows returns `results=[]`.

## Input/Output Examples

The table below shows only three of the 75 fields. It is not a complete 75-field JSON payload that can be submitted directly to Load.

All rows belong to `run_id=demo-shared-01`. Rows 1 and 2 are assumed to be identical across all 75 fields; both rows are retained.

| Source row | recipientState | programYear | totalAmountOfPaymentUsdollars |
| --- | --- | --- | --- |
| 1 | WA | 2018 | "10.00" |
| 2 | WA | 2018 | "10.00" |
| 3 | WA | 2018 | "" |
| 4 | WA | 2019 | "5.55" |
| 5 | CA | 2018 | "-2.50" |
| 6 | CA | 2018 | "0.00" |
| 7 | CA | 2019 | "" |

Records from other runs are excluded, even if their contents are identical.

The proposed client interface is `POST` with `Content-Type: application/json` and the header `X-TLQ-Run-Id: demo-shared-01`.

### Count Only

Request: `{"metrics":["count"]}`.

```json
{"runId":"demo-shared-01","rulesVersion":"provisional-v1","results":[{"count":7}]}
```

### Ungrouped Amount Aggregation

Request: `{"metrics":["count","sum","avg"]}`.

```json
{"runId":"demo-shared-01","rulesVersion":"provisional-v1","results":[{"count":7,"amountCount":5,"sum":"23.05","avg":"4.6100"}]}
```

### Group by State

Request: `{"groupBy":["state"],"metrics":["count","sum","avg"]}`. The `results` array is:

```json
[
  {"state":"CA","count":3,"amountCount":2,"sum":"-2.50","avg":"-1.2500"},
  {"state":"WA","count":4,"amountCount":3,"sum":"25.55","avg":"8.5167"}
]
```

### Group by Year

Request: `{"groupBy":["year"],"metrics":["count","sum","avg"]}`. The `results` array is:

```json
[
  {"year":"2018","count":5,"amountCount":4,"sum":"17.50","avg":"4.3750"},
  {"year":"2019","count":2,"amountCount":1,"sum":"5.55","avg":"5.5500"}
]
```

### Group by State and Year

Request: `{"groupBy":["state","year"],"metrics":["count","sum","avg"]}`. The `results` array is:

```json
[
  {"state":"CA","year":"2018","count":2,"amountCount":2,"sum":"-2.50","avg":"-1.2500"},
  {"state":"CA","year":"2019","count":1,"amountCount":0,"sum":null,"avg":null},
  {"state":"WA","year":"2018","count":3,"amountCount":2,"sum":"20.00","avg":"10.0000"},
  {"state":"WA","year":"2019","count":1,"amountCount":1,"sum":"5.55","avg":"5.5500"}
]
```

### Filter by Both State and Year

Request: `{"filters":{"state":"WA","year":"2018"},"groupBy":["state"],"metrics":["count","sum","avg"]}`. The `results` array is:

```json
[{"state":"WA","count":3,"amountCount":2,"sum":"20.00","avg":"10.0000"}]
```

### Invalid Amounts and Empty Results

Suppose another run contains a single row with the amount `"12oops"`. A count-only query returns `count=1`. A request for `sum` or `avg` fails the entire HTTP request with status `422`:

```json
{"error":"INVALID_AMOUNT","message":"A nonempty amount is invalid; no aggregate results returned"}
```

For a nonexistent run, an ungrouped amount query returns `results=[{"count":0,"amountCount":0,"sum":null,"avg":null}]`.

For a nonexistent run grouped by state, return `results=[]`. Neither case is a database error or an invalid `run_id` parameter.

## Items to Confirm Together

- Verify that both implementations use the same field mappings, `run_id` transport, allowlists, `COUNT(*)` behavior, and duplicate-row semantics.
- Agree on negative amounts, leading-zero length limits, no trimming, missing/invalid amount handling, and failure of the entire request when an invalid amount is found.
- Confirm `DECIMAL(20,2)`, two decimal places for `sum`, four for `avg`, `HALF_UP`, and final exact formatting based on `SUM/amountCount`.
- Align the production character set/collation, state/year case sensitivity, grouping of empty strings, deterministic ordering, and JSON field names.
- Confirm that count-only queries do not validate amounts, and that no-match and all-missing-amount results are identical.
- Agree on shared test data, representative runs, performance-experiment queries, workloads, and the records included in each measurement. The two `run_id` values may differ, but input contents and query conditions must match.
- Decide whether the current application limits should be shared: a 64 KiB request, 10,000 groups, and a 5 MiB complete response. Exceeding a limit must produce an error, not truncated statistics.
- Verify compatibility with the final Aurora engine version and region. Reference testing does not establish cloud compatibility or final approval of the proposed rules.

## Internal Reference Evidence

The local MySQL 8.4.9 / Connector/J 8.4.0 Query report query-mysql-it-5ae74120-0604-41b6-9c22-a1fa13f924f3.json passed 9 checks, including 30 aggregation/filter comparisons across six previously loaded runs. The examples above are manually derived expected examples, not captured detail output or new database fixtures. The original documentation-only milestone changed no code/schema/data, executed no SQL, and created/deployed/committed/pushed nothing. The separate _EN copy is intended for teammate sharing and omits these internal records.
