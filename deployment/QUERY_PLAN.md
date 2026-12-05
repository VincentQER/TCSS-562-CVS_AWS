# Minimal Query Plan and Shared-Alignment Draft

provisional-v1 is implemented; see [Query](QUERY.md) for rules, HTTP, and validation commands.
Keep the historical alternatives and outstanding agreement items below; they do not imply missing implementation or final shared approval.

## Confirmed requirements

- Require exactly one nonblank run_id; reject missing IDs and cross-experiment queries.
- Support state/year filters/grouping and COUNT/payment SUM/AVG.
- Preserve source duplicates, without Record_ID deduplication or DISTINCT.
- Parameterize filters and allowlist fields; reject client SQL/expressions/table/sort fragments.
- Amounts are text; never rely on implicit numeric conversion or change existing data.
- Prefer MySQL GROUP BY/COUNT/SUM/AVG, not Java detail-row aggregation.
- Local real Load/Query tests passed; Query report 5ae74120-0604-41b6-9c22-a1fa13f924f3 is PASSED, with the original failure retained. Aurora, deployed handlers, and performance remain unverified.

## Proposed minimal interface (pending teammate agreement)

POST application/json, provisional X-TLQ-Run-Id; proposed body filters/groupBy/metrics, with only state/year filters.
groupBy permits empty/state/year/both. metrics permits count/sum/avg. Reject unknown fields, duplicates, wrong types, or custom expressions.

| API allowlist name | Fixed column/meaning |
| --- | --- |
| state | recipientState |
| year | programYear |
| count | Proposed all matching rows, like COUNT(*) |
| sum / avg | totalAmountOfPaymentUsdollars |

Names, exact COUNT semantics, filter syntax/comparison remain pending, not a final contract.

## Database aggregation and parameterization

Always WHERE run_id = ?. The server adds fixed optional state/year columns/placeholders and binds string values, avoiding numeric comparison of text years.
Restrict table configuration and map GROUP BY/metric expressions/ORDER BY only from fixed allowlists.
MySQL filters/groups and computes COUNT(*), SUM(amount_decimal), AVG(amount_decimal). JDBC reads aggregates and validation counts only.
No DISTINCT or exclusion of invalid rows that changes COUNT/hides errors.
Count-only need not parse amounts; SUM/AVG use the agreed amount rules.
Query only after every Load succeeds; incomplete/uncertain runs are not complete experiments.
Any result-count/byte limit must fail before response, not truncate input rows or silently omit groups.

## Two amount strategies (final choice pending)

Both preserve all 75 JSON fields, original text, and duplicate records.

| Aspect | Option 1: additional typed column at Load | Option 2: validation and explicit conversion at Query |
| --- | --- | --- |
| Storage | Add nullable amount_decimal DECIMAL(p,s) alongside text | Keep existing text table |
| Validation | Load validates whole batch; Java BigDecimal/setBigDecimal | MySQL classifies missing/valid/invalid filtered values, then safe CASE/CAST |
| Aggregation | GROUP BY/SUM/AVG directly over DECIMAL | GROUP BY/SUM/AVG over validated DECIMAL expression |
| Benefit | Validate once; simpler repeat queries; fewer invalid numeric values | No migration; preserve verified Load/schema; suitable now |
| Cost | Schema/Load/test changes; separately approved backfill/new experiments | Revalidate/convert every query; more database CPU/SQL complexity |
| Invalid nonempty amount | Proposed whole-batch Load rejection/rollback | Proposed whole-query rejection, no partial results |
| Existing data | Do not add/backfill now; distinguish unvalidated from genuinely missing rather than conflating NULL | Read-only access to existing experiments |

Option 2 is recommended at this stage to preserve data; any later option-1 migration requires shared agreement, not this task.
Option 1 must maintain consistency between raw/derived values: no implicit setString conversion or treating every derived NULL as validated missing data.
If a later design admits invalid raw values, explicitly model validity; never disguise invalid as missing. That policy is not assumed now.

### Option 2 execution design

1. Within one read-only statement/CTE, restrict run_id and optional state/year filters.
2. Classify original amounts MISSING/VALID/INVALID using full syntax/scale/range checks, not CAST success.
3. Match the entire string and reject forbidden characters including trailing newlines; permissive final-newline anchors are insufficient.
4. Check integer/fractional digits, bounds, and consistent leading-zero rules against p/s before converting. Do not cast first and inspect overflow/truncation/rounding afterward.
5. Derive amount_decimal with CASE WHEN VALID THEN CAST(raw_amount AS DECIMAL(p,s)) ELSE NULL END while retaining an independent invalid flag.
6. CAST must be inside the valid CASE branch, not dependent on WHERE-first, materialization, or left-to-right AND evaluation.
7. MySQL returns allowlisted groups, COUNT(*), COUNT(amount_decimal), SUM, AVG, and invalidCount.
8. Any invalidCount > 0 fails the whole amount request, e.g. 422 / INVALID_AMOUNT: no zero substitution, silent missing classification, or partial groups.
9. Read/check all groups before success. Fail on conversion warnings, aggregate overflow, or unverifiable results.

Classification/conversion/aggregation share a statement and read snapshot to avoid concurrent-change gaps.
Keep missing/invalid rows in counts; never WHERE-filter to VALID only. Explicitly treat no-match validation counts as zero.
Production SQL follows this design. Real boundary tests, rather than unit tests alone, establish safe CASE behavior; see current Query evidence.

## Proposed null, precision, and rounding rules (pending shared approval)

1. Ordinary decimals only: no exponents, thousands commas, currency symbols, or trailing characters. Align signs/leading zeros.
2. Proposed no trimming: empty/SQL NULL means missing, spaces invalid. Load currently writes strings, so SQL NULL is defensive.
3. Proposed DECIMAL(20,2): 18 integer and 2 fractional digits maximum. Reject syntax/range/scale failures; do not round, truncate, or clamp individual values.
4. Proposed COUNT of every match; SUM/AVG exclude missing. Return COUNT(amount_decimal) as amountCount to check the denominator.
5. Invalid policy differs by strategy: option 1 rejects Load batch; option 2 rejects amount Query. Align dirty-data/error assumptions for comparisons.
6. Exact DECIMAL SUM, never FLOAT/DOUBLE. The aggregate can exceed per-record range; do not recast SUM to DECIMAL(20,2). Agree on aggregate overflow/error.
7. Proposed SUM string with 2 decimals, AVG string with 4 decimals, final HALF_UP; not final shared agreement.
8. MySQL AVG/division intermediate precision depends on div_precision_increment. Avoid double rounding; align session/output precision and negative midpoint behavior and test boundaries.
9. Final exact SUM/amountCount division may be formatted with BigDecimal per already-aggregated group. This is not Java detail aggregation. This path needs shared approval; MySQL still performs GROUP BY/COUNT/SUM/AVG.
10. Proposed no-valid-amount sum/avg JSON null, not zero; ungrouped no-match count=0, amountCount=0, sum=null, avg=null; grouped no-match empty array.

MySQL SUM/AVG over DECIMAL return exact numeric types, but CAST is not input validation:
- https://dev.mysql.com/doc/refman/8.4/en/cast-functions.html
- https://dev.mysql.com/doc/refman/8.4/en/aggregate-functions.html
- https://dev.mysql.com/doc/refman/8.4/en/precision-math-rounding.html

## Shared confirmation checklist

- Method, header/body names, run_id format, state/year syntax and exact matching.
- Case/whitespace/empty-state/year grouping, normalization, unknown-value representation.
- COUNT(*) definition, missing amount exclusion, amountCount output.
- Amount syntax/signs/trim/range/invalid policy and whole-request status.
- Per-record precision, SUM/AVG scales/rounding, all-empty/no-match output.
- Keys/field names/order/group/byte limits: fail, never truncate.
- Choose the strategy; additional columns/Load changes/backfill need separate authorization.
- AVG intermediate precision and final per-group Java formatting, with matching exact rounding.
- Confirm Aurora version, cloud networking/regions, and permissions; no resource creation is authorized by this plan.

## Validation status and follow-up

Historical 48 unit tests passed; the user ran the newer hidden-password real read-only MySQL tests: 9 checks, including 30 aggregate/filter comparisons. Preserve the first failure history.
Unit tests cover required run_id, allowlist rejection, binding, amount syntax/precision, duplicates, empty results.
Real tests should establish SQL GROUP BY/COUNT/SUM/AVG, no invalid-to-zero CASE conversion, overflow safety, missing denominators, and rounding boundaries.
Compare existing loaded runs read-only against independent state/year/group references. New fixtures require authorization; do not modify old data.
Prepare separate HTTP/Aurora validation without treating local results as cloud performance evidence.
