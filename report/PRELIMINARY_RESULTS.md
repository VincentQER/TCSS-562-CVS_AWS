# Preliminary Results

These observations support correctness and instrumentation checks for the synchronous RDS pipeline. They do not yet establish a controlled performance ranking against S3 Events or SQS. **Verified** denotes this project's independently checked result; **Published** denotes Joe's uploaded metrics, inspected and arithmetically checked here but not independently validated against his deployed system. **Pending** means the necessary observation or confirmation is unavailable.

## 10K comparison

| Implementation | Source/status | Independent rounds / invocation samples | Batch size | Concurrency | Correctness: rows; USD; overall/state/hospital | Whole-round ms |
|---|---|---|---|---|---|---:|
| Synchronous client | [S10], Verified | 1 round; Transform 50, Load 50, Query 3; Prepare 1 | 200; final 198 | Serial client=1 | 9,998; 1,987,117.96; 1/51/5; all groups checked | 283,579.424 |
| S3 Events | Pending 10K evidence | Pending | Pending | Pending | Pending | Pending |
| SQS | Pending 10K evidence | Pending | Pending | Pending | Pending | Pending |

All following timing statistics are milliseconds in **Min / Max / Avg** order.

| Implementation | Transform processing (N) | Load processing (N) | Query processing (N) | Handoff or source-specific latency (N) |
|---|---|---|---|---|
| Synchronous client [S10] | 64.054 / 127.691 / 83.332 (50) | 440.724 / 713.345 / 529.397 (50) | 307.489 / 442.321 / 358.477 (3) | T2-T1: 2405 / 4123 / 2859.820 (50); missing=0, negative=0 |
| S3 Events | Pending | Pending | Pending | Pending |
| SQS | Pending | Pending | Pending | Pending |

The synchronous processing intervals run from the in-handler monotonic start to the final processing-header update before return. Its handoff uses the agreed Transform-completion T1 to Load-entry T2. Whole-round time runs from client preparation-start through final Query validation, including readiness/authentication and one Prepare; the post-Prepare TLQ-only interval is 272,304.605 ms. Prepare's server operation is 562.647661 ms (N=1), and its HTTP round trip is 895.515 ms (N=1). There are 103 raw Transform/Load/Query timing records, with no missing processing samples.

For both absent comparison rows, invocation boundaries, CSV identity and whole-round boundary alignment remain Pending; no configuration from a larger run is substituted.

## 100K comparison

| Implementation | Source/status | Independent rounds / invocation samples | Batch size | Concurrency | Correctness: rows; USD; overall/state/hospital | Reported round/pipeline ms |
|---|---|---|---|---|---|---|
| Synchronous client | [S100], Verified | 1 round; Transform 500, Load 500, Query 3; Prepare 1 | 200; final 198 | Serial client=1 | 99,998; 15,186,617.30; 1/56/136; all groups checked | 2,972,741.540; preparation-start -> final Query validation |
| S3 Events | [J-SUM], [J-RAW], Published | 104 invocation rows: dispatcher 2, processor 1, loader 100, query 1; independent round count Pending | Pinned source=1,000; actual run Pending | Loader intervals overlap; configured/peak concurrency Pending | Pending independent correctness evidence | 54,104 (N=1 Query row); source-defined latest-dispatcher-start -> Query Inspector end; alignment Pending |
| SQS | Pending matched 100K evidence | Pending | Pending | Pending | Pending | Pending |

### Function runtime and handoff observations

Milliseconds, in **Min / Max / Avg** order. The two instruments and stage mappings are not interchangeable.

| Implementation / function | Samples | Min / Max / Avg ms | Boundary / interpretation |
|---|---:|---|---|
| Synchronous Transform [S100] | 500 | 46.433 / 560.217 / 82.879 | Monotonic in-handler start -> final processing-header update before return |
| Synchronous Load [S100] | 500 | 557.424 / 6857.282 / 641.352 | Same boundary, including database work/commit acknowledgment |
| Synchronous Query [S100] | 3 | 531.765 / 5702.369 / 2294.359 | Same boundary; three different query groupings |
| Synchronous Transform-to-Load [S100] | 500 | 2424 / 6027 / 3320.142 | Agreed T2-T1, including client and transport/scheduling; missing=0, negative=0 |
| S3 dispatcher [J-SUM], [J-RAW] | 2 | 5815 / 6548 / 6181.500 | Inspector creation/startTime -> finish runtime sample; two export rows, not proven two experiment repetitions |
| S3 processor [J-SUM], [J-RAW] | 1 | 38325 / 38325 / 38325.000 | Inspector boundary; processes a source partition and writes output objects, not one 200-record Transform sample |
| S3 loader [J-SUM], [J-RAW] | 100 | 701 / 3731 / 1414.880 | Inspector boundary; later metrics persistence excluded in pinned source |
| S3 query [J-SUM], [J-RAW] | 1 | 1762 / 1762 / 1762.000 | Inspector boundary; pinned query code includes email sending |
| S3 event-to-loader latency [J-SUM], [J-RAW] | 100 | 463 / 4927 / 1552.110 | Pinned source: loader startTime minus S3 eventTime; 100 non-null values, no negatives in export; not agreed Transform T1 |
| S3 agreed Transform-to-Load T2-T1 | Pending | Pending | Matching Transform-completion timestamps and batch correlation not established by export |
| SQS function processing and handoff | Pending | Pending | Matched 100K evidence and boundaries Pending |

The S3 summary was checked against its raw Markdown export: all four function counts and runtime Min/Max/Avg agree, as do the 100 event-latency values. All 104 rows have distinct request IDs and status `SUCCEEDED`. This checks the published metric arithmetic, not that the table contains exactly one isolated input run or that the business results are correct. The `invocations` column is an Inspector/container counter; sample counts here count export rows, not the sum of that column.

The Query row's `total_pipeline_time_ms=54104` agrees numerically with `2026-11-27 05:57:31.741` minus the latest preceding dispatcher `start_time` of `2026-11-27 05:56:37.637`. Another dispatcher row starts at `05:48:26.558`. The pinned source selects the latest dispatcher timestamp by function name and time, without a round ID. We therefore retain 54,104 ms as a **published source-defined interval**, not as an aligned equivalent of this project's 2,972,741.540 ms round timer. We do not infer its CSV upload start, Prepare/reset scope or complete experiment membership from these timestamps.

The synchronous 100K round retained 1,003 raw timing records, with no missing processing/handoff samples and no negative handoffs. Prepare's server operation was 5,969.690606 ms (N=1), and its client HTTP round trip was 7,555.780 ms (N=1). The post-Prepare TLQ interval was 2,954,902.889 ms (N=1); the Prepare-HTTP-start-to-final-validation interval was 2,962,594.751 ms (N=1). The primary round elapsed 2,972.741540 seconds. These preserve distinct starts; none excludes client orchestration between application requests. Source inspection clarifies that the server Prepare value surrounds `preparer.prepare()` and is not the complete Prepare handler duration.

## Configuration, interpretation, and unresolved comparisons

The synchronous 10K and 100K rounds used the same verified RDS configuration and deployed package: MySQL 8.4.11, `db.m7g.xlarge`, Single-AZ, 20 GiB gp3/3,000 IOPS/125 MiB/s, `us-east-2`; Java 21/x86_64/512 MiB per function. Full before/after code hashes, RevisionIds and actual configuration are saved with each round. Joe's actual per-round memory, database parameters and complete deployment configuration are **Pending**; source configuration examples or screenshot labels are not substituted as verified invocation settings.

The 100K synchronous result is one round. Function sample counts describe invocations within that round, not independent repeated trials. Clock-offset bounds, controlled cold/warm measurements, matched batch/concurrency settings, and cross-implementation CSV SHA256 equality remain Pending. Before comparing whole-round latency, both teams must confirm common start/end events and treatment of reset/preparation, upload, triggering, final Query, email and metrics persistence. S3 eventTime is not automatically Transform completion. No architecture speedup, causal explanation, cost ranking or cross-scale SQS extrapolation is claimed from the present evidence.

Costs remain **Pending**. Collect the usage, billing allocation and dated regional pricing evidence listed in [Experimental Method](EXPERIMENTAL_METHOD.md#cost-data-to-collect), then compute costs under a shared boundary. No unverified monetary amount is filled in. Related Work citations also remain Pending.

## Sources and provenance

- **[S10]** [Verified follow-up report](../test-output/rds-followup-sequence-20261127-01/FINAL_REPORT.md) and `results.json`; run `run-20261127T051736Z-7d826b0b9b0943c5bc90e08b8f476766`. Raw timing: `test-output/rds-followup-sequence-20261127-01/first-RDS-10K/runs/run-20261127T051736Z-7d826b0b9b0943c5bc90e08b8f476766/timing.jsonl`; SHA256 `8c9cc7a1146f4d30edeb73c125e14a9bd4ab4f2d23c4fa11ed3245069ae33a08`. Before/after actual configuration: the same evidence root's `first-RDS-10K/actual-runtime-config.json`.
- **[S100]** [Verified 100K report](../test-output/rds-single-100k-20261127-01/FINAL_REPORT.md), `results.json`, and `first-RDS-100K/independent-verification.json`; run `run-20261127T052845Z-20305044639f483d811fb3057e9fab65`. Raw evidence paths, input hash, actual configuration and timing SHA256 are indexed in [EXPERIMENT_NOTES.md](EXPERIMENT_NOTES.md#evidence-map).
- **[J-SUM]** Joe's uploaded [S3 Events 100K summary](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/de827fe859ddaddfaecd469de1395ed24fa5aa73/s3-event-control-flow/metrics/100K_SUM.md), pinned repository commit `de827fe859ddaddfaecd469de1395ed24fa5aa73`; Git blob SHA `f0a6375550a00c84b2ea509d7ba5fd0d8f18b7c5`.
- **[J-RAW]** Joe's uploaded [S3 Events 100K invocation export](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/de827fe859ddaddfaecd469de1395ed24fa5aa73/s3-event-control-flow/metrics/100K_tlq_saaf_invocations.md), same commit; Git blob SHA `2f52fdbfd4119b80d0d61cae3ceb930c7e47755f`. Numeric runtime/event latency fields are milliseconds by the pinned implementation; timestamp columns are displayed calendar timestamps whose session/timezone rendering needs confirmation.
- **[J-CODE]** Same commit's [Inspector](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/de827fe859ddaddfaecd469de1395ed24fa5aa73/s3-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/saaf/Inspector.java), [recorder](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/de827fe859ddaddfaecd469de1395ed24fa5aa73/s3-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/database/SaafInvocationRecorder.java), [Load handler](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/de827fe859ddaddfaecd469de1395ed24fa5aa73/s3-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/load/LoadHandler.java), [Query repository](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/de827fe859ddaddfaecd469de1395ed24fa5aa73/s3-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/query/PaymentQueryRepository.java), and [processor](https://github.com/passakornsdev/tlq-pipeline-with-aws/blob/de827fe859ddaddfaecd469de1395ed24fa5aa73/s3-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/transform/ProcessorHandler.java). These establish the inspected source's metric/batch semantics, not a verified deployment-to-run mapping. They use `startTime` for S3 latency; the older `initializationTime` finding from commit `98fa19f...` is not applied to these published measurements.

This draft was assembled from existing local evidence and read-only GitHub sources. No test, AWS resource operation or GitHub push was performed.
