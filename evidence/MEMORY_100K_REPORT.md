# Memory-adjusted RDS 100K correctness and timing report

Status: PASSED. Exactly one authorized 100K round was executed. No other data round, deployment, IAM, network, Secret or database instance change was performed.

Run ID: `run-20261129T193139Z-458071eef0fb47c89605ffaaf1dabfea`.

## Source and correctness

Input: `test-data/100K_RECORDS.csv`.

SHA256 recorded before starting: `c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5`.

This is byte-identical to the previously validated 100K input recorded in the historical reference report.

| Check | Expected | Actual | Result |
|---|---:|---:|---|
| Records | 99,998 | 99,998 | PASSED |
| Total amount USD | 15,186,617.30 | 15,186,617.30 | PASSED |
| Overall groups | 1 | 1 | PASSED |
| State groups | 56 | 56 | PASSED |
| Hospital groups | 136 | 136 | PASSED |

Independent Python CSV/Decimal recomputation compared every count and sum in all three Query responses, not just group totals. Original duplicate records were retained. This exact source has ASCII grouping labels: 141 case-sensitive hospital labels collapse to 136 under the inspected utf8mb4_0900_ai_ci case-insensitive contract. The offline verifier folds ASCII case only, preserves trailing spaces and distinguishes NULL from empty; it rejects unsupported non-ASCII grouping labels. The complete recomputed reference also matches the frozen historical independent reference. Production SQL and transformation logic were unchanged.

## Execution and actual configuration

Prepare exactly once; 500 serial Transform/Load pairs (499 batches of 200 and a final batch of 198), then three serial Queries. Client concurrency 1; no automatic Load retries, repeated Prepare, rollback or additional round. Profile tcss562-dev was verified as arn:aws:iam::803964124311:user/tlq-dev; only read-only GetFunctionConcurrency snapshots used the separately verified tcss562-admin identity. All other reads and data calls used tcss562-dev. Region us-east-2.

Before/after full safe Lambda configurations, code hashes, RevisionIds, concurrency reservations and RDS configurations matched within this round. Relative to the preserved 512 MiB baseline, only the expected memory values and associated RevisionIds were accepted as pre-run changes. Actual memory: Prepare 512 MB, Transform 1769 MB, Load 640 MB, Query 1024 MB. All four functions: java21, x86_64, timeout 30 seconds. Reserved concurrency Prepare=1, Load=2, Query=2; Transform unreserved. Reservation caps differ from actual serial client scheduling.

RDS tcss562-sync-rds-mysql remained available: MySQL Community 8.4.11, db.m7g.xlarge, Single-AZ, private encrypted 20 GiB gp3, 3000 IOPS, 125 MiB/s, default.mysql8.4 in-sync. Isolated schema tcss562_sync_rds_v1. Previous JDBC/TLS inspection recorded utf8mb4/utf8mb4_0900_ai_ci, UTC, global SQL mode NO_ENGINE_SUBSTITUTION and JDBC session STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION with VERIFY_IDENTITY. Those session settings were not freshly inspected through an administrator JDBC connection this round; deployed connection code/configuration was unchanged.

## Timing summary

All values are milliseconds. Processing measurements are custom handler monotonic durations, NOT SAAF.

| Measurement | Samples | Min | Max | Avg | Missing/invalid | Negative |
|---|---:|---:|---:|---:|---:|---:|
| transform handler processing | 500 | 21.541294 | 119.639051 | 25.286437 | 0 | 0 |
| load handler processing | 500 | 349.840888 | 5493.937894 | 416.760155 | 0 | 0 |
| query handler processing | 3 | 371.425168 | 2985.724949 | 1267.209493 | 0 | 0 |
| Transform to Load handoff | 500 | 2383.000000 | 5586.000000 | 3216.050000 | 0 | 0 |

Raw timing.jsonl contains 1003 records: Transform 500, Load 500, Query 3. All run IDs, batch IDs, forwarded T1 values and T2-T1 differences were verified. Prepare timing is stored separately in summary/metrics, not silently included in timing.jsonl function samples.

| Original duration field | Milliseconds |
|---|---:|
| roundPreparationThroughFinalQueryElapsedMs | 2767911.917000 |
| preparationHttpThroughFinalQueryElapsedMs | 2757808.523000 |
| rdsReadinessElapsedMs | 8801.485000 |
| preparationElapsedMs | 5970.058258 |
| preparationRequestElapsedMs | 7530.305000 |
| tlqElapsedMs | 2750143.552000 |

Round boundary: client preparation-start through completion of final Query response validation, including readiness/authentication and one Prepare. The Prepare-HTTP-start variant excludes earlier readiness/authentication. Prepare handler and HTTP request durations are distinct. TLQ duration starts after successful Prepare and ends at final Query validation. CSV batching, control-plane snapshots and independent verification are outside the round boundary. Original elapsed fields retain their existing definitions.

T1 is UTC epoch milliseconds recorded after Transform conversion immediately before response construction/return; T2 is UTC epoch milliseconds at Load handler entry. Handoff includes response transfer, client forwarding/signing, request transfer and scheduling, not pure network latency or SQS waiting. Cross-environment clock error remains unmeasured; negative values are preserved, not clamped. Processing boundaries exclude later client evidence persistence and are not equivalent to SAAF runtime, billed Lambda duration or metrics-table write costs. Execution startup/cache effects are not separated; this subsequent run is not proven warm and is not a formal benchmark.

## Evidence and final state

Raw run evidence: `test-output/rds-memory-100k-20261129-04/memory-adjusted-RDS-100K/runs/run-20261129T193139Z-458071eef0fb47c89605ffaaf1dabfea`.

source-before-run.json records the pre-run SHA256. memory-adjusted-RDS-100K retains independent-verification.json, timing-comparison.json, actual-runtime-config.json, client logs and every raw run artifact. Original responses, metrics.jsonl, timing.jsonl, manifest, readiness and target/settings snapshots remain unchanged. results.json preserves full precision timing and all original duration fields. evidence-sha256.json inventories the sequence evidence.

All submitted client/read-only requests completed; no local round lock remains. Final business table contents are from this 100K round. Previous Aurora resources, Secrets, runtime permissions, rollback/deployment packages, logs and historical reports are preserved. No temporary helper was recreated. No further or larger test was launched. Only local offline verification/orchestration/report tools were added.

Local validation: six offline verifier tests passed, covering complete saved-run checks, case-insensitive exact-input grouping, count/sum/missing-group corruption, T1 mismatch/missing samples, source hash rejection and signed negative latency preservation.

Root-level delivery copies: `timing.jsonl` (byte-identical to the raw run file), `actual-runtime-config.json` (actual before/after Lambda and RDS configuration), and `JOE_MESSAGE_DRAFT.txt` (draft only; not sent). The original all-512-MB baseline and successful report remain in `test-output/rds-single-100k-20261127-01`.
