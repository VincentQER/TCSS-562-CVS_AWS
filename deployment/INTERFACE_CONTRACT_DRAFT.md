# Client-Synchronous TLQ Interface Contract Draft v0.3

This document-only revision changes no implementation and deploys or calls nothing in AWS. Confirmed decisions and pending proposals are distinguished; proposals are not final rules.

## Confirmed decisions

- Use Aurora MySQL in us-east-2, not PostgreSQL. Historical draft: instance class/version were pending; see the current deployment documents for the later selection.
- Preserve Transform's existing 75-string-field JSON contract. Load accepts an array.
- Preserve every duplicate CSV record; do not deduplicate by Record_ID or make it unique.
- Load uses plain INSERT each time and run_id isolation, without deduplication, UPSERT, or overwrite.
- Do not implement load_batches, content hashes, or batch retry idempotency. The previous (run_id, batch_id) replay-prevention design is obsolete for this version.
- Use a separate transaction per batch; commit only after the whole batch succeeds. Roll back transaction failures without partial success.
- The client does not automatically retry Load. Stop and report the run if commit outcome is uncertain; do not resend the batch.
- Retained duplicate records contribute to COUNT, SUM, and AVG. Do not remove them with DISTINCT.
- Null-amount aggregation remains pending; preserving duplicates does not mean treating empty amounts as zero.

## Proposed Load interface

| Item | Current proposal | Status |
| --- | --- | --- |
| HTTP method/type | POST, application/json | Pending shared agreement |
| Body | Existing array of 75-string-field objects | Existing data contract |
| Experiment header | X-TLQ-Run-Id | Name, format, length, and lifecycle pending |
| Batch header | X-TLQ-Batch-Id is not required or used for idempotency | Agree separately if diagnostic tracing is needed |
| Starting-record header | X-TLQ-Start-Record is not required | Agree separately if source-position tracing is needed |
| Source identity/primary key | source_row_number may support tracing; the earlier composite source identity is not a minimum-interface requirement | Retention, numbering, and primary key pending; no retry idempotency based on it |
| Success response | Proposed committedRecords: records committed by this transaction; remove replayed | Count meaning confirmed; response name pending |
| Transaction | One complete commit per batch; failure rollback; no batch ledger | Confirmed |

### Client failure handling and experiment integrity

- Return success only after the database acknowledges commit. Repeating a successful request may insert again; there is no idempotency guarantee.
- Do not automatically retry Load for HTTP errors, disconnects, or timeouts. Do not enable implicit POST retries.
- If a write/commit fails and rollback is confirmed, that batch adds no committed records. Earlier successful batches remain.
- A disconnect during commit or missing client success response may mean either committed or uncommitted. Do not claim rollback or zero inserted rows.
- Stop an uncertain run immediately. Do not resend, continue later batches, or produce a formal Query experiment result.
- Do not automatically delete committed data. Agree on later investigation/cleanup/new-run procedures so incomplete runs are not reported as complete.
- Error shape/status and experiment-state recording remain pending. Do not restore batch registration or content hashes.

## Types and validation: pending agreement

- Amounts: DECIMAL with Java BigDecimal is proposed. Precision, scale, negatives, thousands separators, overflow, and extra fractional digits remain pending. Never silently truncate or round.
- Dates: validate real calendar dates strictly without correcting nonexistent dates. Support the one- or two-digit months/days actually present in samples; reject trailing characters. Year syntax and other accepted formats remain pending.
- Distinguish empty strings, spaces, missing fields, and JSON null. Trimming and SQL NULL mappings remain pending.
- Invalid date/amount rules remain pending. If rejected as a batch failure, roll back the whole batch, not a partial subset.
- Keep IDs, ZIP codes, and NDC as strings with leading zeros. Record_ID is not unique.
- Year/count database types and valid ranges remain pending; DATE is provisionally suggested for dates.
- Determine field lengths from full data and align them. utf8mb4 is proposed; collation, case comparison, and overlength handling remain pending. No silent truncation.

## Proposed Query interface

- Require run_id to isolate experiments; parameter naming/format remain pending.
- Support state/year filters and state, year, or combined grouping. Names, boundaries, and empty-value behavior remain pending.
- Include COUNT, payment SUM, and payment AVG; preserve each duplicate's contribution, without DISTINCT aggregation.
- COUNT(*) versus COUNT(column) and NULL handling were pending in this draft; the implemented provisional rules are described in the Query documents.
- Bind filters with parameters; map grouping fields/metrics from server allowlists, never arbitrary client SQL.
- SUM/AVG calculation/response precision, scale, rounding, all-null/no-match output remain pending. Decimal strings are proposed for amount results.
- Response field names, ordering, and pagination/result limits remain pending.

## Shared follow-up

Align experiment IDs, optional source tracking, primary key, errors, conversions, and expected aggregates.
Agree separately on dataset equality checks. Current Load has no batch hashes, ledger, or retry idempotency.
Confirm deployed Load/Query networking and region. Existing Transform is in us-west-2; Aurora is planned for us-east-2.
