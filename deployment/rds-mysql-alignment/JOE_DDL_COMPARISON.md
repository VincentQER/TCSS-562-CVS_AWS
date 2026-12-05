# Joe payments_raw DDL: local alignment comparison

## Pinned Joe source resolves UUID and runtime-index questions - 2026-11-26

Source inspected through the GitHub connector at commit `98fa19f6891160155fa57fccaa1cfbedf714d2a3` in passakornsdev/tlq-pipeline-with-aws. Eight original source files are preserved under `test-output/joe-source-98fa19f6891160155fa57fccaa1cfbedf714d2a3`; all eight local Git blob SHA values match the commit tree. The manifest includes source URLs and SHA256. These are SOURCE observations, not Joe's deployed code/hash/configuration, live indexes, database defaults or measured results. No access to Joe's AWS resources occurred.

| Source evidence | Conclusion |
| --- | --- |
| SQS DispatcherHandler line209 calls UUID.randomUUID() for every extracted PaymentRecord; LoadHandler passes row.recordUuid to repository | UUID is per input occurrence, not derived from business contents. Equal business rows get independent random UUIDs (subject to ordinary collision risk). Same delivered message retains its carried UUID |
| SQS LoadRepository lines83-85 INSERT ... ON DUPLICATE KEY UPDATE and UNIQUE(record_uuid) | Upsert targets repeated carried identifiers; it does not by itself deduplicate identical original payment contents. Re-running Dispatcher regenerates identifiers, so this is not global exactly-once across redispatch/reset |
| S3 LoadRepository line99 plain INSERT into payments_raw; runtime DDL lacks record_uuid | No UUID/upsert adaptation is needed for our synchronous INSERT contract. Its separate loaded_destination_objects INSERT IGNORE is not the payment INSERT; supplied runtime DDL has no unique object_key, so do not claim this is proven effective object deduplication |
| S3 Dispatcher lines105-107; SQS lines129-132 | Each handler invocation drops named tracking/payment tables, not every database table. SQS does not drop saaf_invocations in that method. Do not equate a logical round with exactly one invocation without deployment/event evidence |
| Both LoadRepository.ensureSchema definitions | No state/hospital secondary indexes. SQS retains its architectural UUID unique index; S3 payments table has only id primary key |
| sql/payment_aggregates.sql | Has idx_payments_raw_recipient_state and teachingHospitalName(255) prefix index, but runtime recreation does not include them. A pre-run manual index on dropped tables would disappear |

**UUID/INSERT source uncertainty is CLOSED and no longer blocks administrator entry, initialization preparation or a future functional 1K.** Do not add record_uuid, upsert, source deduplication, automatic retry or SQS components to our synchronous implementation. Original duplicates, 200-row serial batches, one Prepare and stop/no-Load-retry remain unchanged.

### Explicit index choices

1. Recommended immediate functional/timing probe: KEEP our validated two nonunique grouping indexes and existing candidate package. Mark the result as this synchronous configuration, not an index-matched Joe benchmark. No change is needed to progress the administrator path or one functional 1K; record both runtime/source index differences.
2. Recommended formal comparison configuration: BOTH sides use the two same grouping indexes in the actual runtime CREATE TABLE paths (or an explicitly timed, repeatable post-create stage before Load). Joe must change/redeploy his runtime definitions if choosing this option; his sql file alone does not establish it. Keep SQS UUID uniqueness as architectural overhead, not something to impose on synchronous/S3 INSERT.
3. Alternative formal comparison: BOTH sides omit these two grouping indexes. Our RDS-specific variant would need an explicitly approved DDL/code/verification/package change; never silently remove them from historical/canonical Aurora definitions. Rebuild and record new hashes if chosen.

Do not require a formal index-equivalence decision before private connection/read-only metadata work. No index change is authorized or applied here. Actual deployed SHOW INDEX and runtime CREATE path still need evidence before claiming physical-index equality.

Other SOURCE differences: S3 batch constant500, SQS1000 versus our required200; S3 explicit batch transaction, SQS repository autoCommit=true versus our one-transaction batch. Preserve our contract and disclose these performance factors. Runtime QueryRepository returns raw grouping values; the standalone SQL applies UNIDENTIFIED display labels, another reason not to equate SQL-file text with runtime behavior. Existing independent correctness validation remains mandatory; actual SQL modes/collations and deployment state are not supplied by this repository.

## Historical DDL-only comparison (superseded where noted above)

## Scope and evidence

2026-11-26. Reference only; no SQL/database connection, AWS call, deployment, build or runtime test. Existing canonical schemas, Java/SQL business logic and immutable packages are unchanged. `joe-payments_raw-20261126.REFERENCE.sql` faithfully transcribes the user-provided DDL with whitespace/SQL-keyword case normalized; it is not a captured SHOW CREATE TABLE result or a replacement migration. `joe-payments_raw-comparison.json` contains the static per-column comparison and reference SHA-256.

Current round preparation actually loads `src/main/resources/aurora/payment_aggregates.sql` through `RoundDatabase.statements()` and qualifies the schema for the selected profile. The RDS review copy is `tables.REVIEW.sql`. Legacy `aurora/schema.sql` is not the canonical round-Prepare definition. Joe uses `tlq`; our isolated RDS schema remains `tcss562_sync_rds_v1`. Schema names need not be equal; do not redirect our guards or privileges to Joe's namespace.

## Column and constraint comparison

| Item | Local canonical round table | Joe supplied table | Assessment |
| --- | --- | --- | --- |
| Column count | 79 | 80 | Only Joe adds record_uuid, immediately after id |
| id | BIGINT AUTO_INCREMENT PRIMARY KEY | Same | Implicit primary-key NOT NULL; neither declares unsigned |
| run_id, source_object_key | VARCHAR(1024) NOT NULL | Same | No uniqueness on source identity |
| 75 business fields | 72 nullable TEXT, recipientState VARCHAR(255), totalAmountOfPaymentUsdollars VARCHAR(64), programYear VARCHAR(32) | Same fields, order, types and nullability | Joe's explicit NULL is equivalent to our omitted NULL declaration for these columns; no business-field default difference |
| loaded_at | TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP | Same | Not used by the three business aggregates; effective session time zone still unobserved |
| record_uuid | Absent | CHAR(36) NOT NULL | No DEFAULT, generated expression or generation mechanism supplied |
| Primary key | id | id | Same |
| Other uniqueness | None | uq_payments_raw_record_uuid UNIQUE(record_uuid) | Uniqueness applies across the whole table, not within run_id |
| State index | Nonunique recipientState index | Absent from supplied DDL | Different write/read cost and possible query plan |
| Hospital index | Nonunique teachingHospitalName(255) prefix index | Absent from supplied DDL | Different write/read cost and possible query plan; a prefix index does not change full-value GROUP BY semantics |
| CREATE behavior | CREATE TABLE IF NOT EXISTS; controlled Prepare explicitly drops two tables first | Plain CREATE TABLE | Not an interchangeable preparation procedure; Joe's round/reset behavior was not supplied |

All 79 shared columns have identical normalized type, nullability, primary-key, auto-increment and default declarations. See the JSON for every shared column. This is static DDL equivalence only: unknown effective charset/collation can change text limits/conversion/grouping. No claim of equal physical row size or runtime execution plan is made.

## UUID and original duplicate retention

DDL alone cannot establish UUID generation or duplicate preservation. The supplied definition does not include UUID(), an application generator, a trigger or a backfill. It also does not establish any INSERT IGNORE, upsert, retry or source-key policy.

- A fresh unique UUID per original source-row occurrence can retain identical payment rows. The unique constraint itself is not business-row deduplication.
- A UUID derived only from business contents/source recordId, or a UUID reused across equal rows, can conflict for legitimate source duplicates. Reusing one UUID per batch also conflicts. Depending on the write path, that can fail a batch or suppress/replace records. Do not assume which happens.
- A deterministic identifier based on a distinct source occurrence could retain duplicates, but its namespace across runs and reset policy must be established because this unique key omits run_id.
- Fresh UUIDs on retry do not provide exactly-once protection and could admit extra copies; our stop/no automatic Load retry rule remains mandatory.

Minimal follow-up to Joe: provide the UUID generation and INSERT binding code (no credentials/data), where it runs, whether it is per source occurrence or content-derived, whether a trigger/default exists outside this DDL, the plain INSERT/IGNORE/upsert behavior, and whether the table is cleared per round or shared across runs. Ask specifically how two identical source rows receive distinct UUIDs. No new test or database mutation is requested here.

Our `JdbcLoadService` explicitly inserts run_id, source_object_key and 75 business fields (77 parameters in round mode), never record_uuid. Directly adopting Joe's NOT NULL/no-default column is incompatible without an approved generator/write-path change. Exact missing-value behavior depends on actual SQL mode; do not infer it. Our loader rejects SQL warnings and stops on failure. Preserve current validated DDL and loader.

## ENGINE, charset, collation and SQL mode evidence

- Joe explicitly reported the collation name `utf8mb4_0900_ai_ci`. Record this as a teammate statement, not observed server/schema/table/column configuration. The scope was not independently established.
- Joe's supplied DDL declares no ENGINE, DEFAULT CHARACTER SET or COLLATE. Our canonical table DDL also omits these. Defaults/inheritance must be inspected; omitted clauses do not prove equality.
- Our runtime requires an InnoDB default before Prepare. Joe's effective table engine/default engine remains unobserved; an engine with different transaction behavior would affect batch atomicity.
- After separately authorized creation, read actual engine, database default charset/collation, table collation, all textual-column charset/collation and actual application connection/session settings. Do not fabricate observations before resources exist.
- Collation can affect case/accent grouping for recipientState/teachingHospitalName and equality of CHAR UUID values. The reported name alone does not establish actual group semantics or unique-key behavior on the future table.
- Global and actual JDBC-session SQL mode remain UNKNOWN. Neither this DDL, the collation statement nor serverTimezone=UTC supplies SQL mode. Current canonical amount SQL remains incompatible with NO_BACKSLASH_ESCAPES.

## Correctness and performance impact

The shared column declarations preserve the existing amount/group field contract. UUID generation/uniqueness, effective collation and engine are outstanding correctness risks; do not claim source-duplicate preservation or matching results yet. Existing 998-row/14493.04/1-36-1 expectations remain unchanged and must later be independently verified under separate authorization.

Joe's additional CHAR(36) column/unique B-tree adds storage, uniqueness checks and index maintenance. Random UUID values may have different index locality from ordered values; the generator is unknown, so no slowdown magnitude is asserted. Our two additional nonunique indexes also cost writes/storage and may affect group-query plans. Their absence on Joe's supplied DDL means this is not yet an identical physical-schema benchmark. Record/disclose differences and agree comparison conditions before formal performance claims; do not add/drop indexes automatically. No EXPLAIN or benchmark was executed.

## Decision

Save Joe's definition as alignment evidence only. Keep our verified schema, duplicates, SQL, 200-row serial execution, failure-stop/no-retry and custom handler timing unchanged. No UUID generation or index migration is implemented. Rollout remains paused and the Lambda update-permission issue remains unresolved.
