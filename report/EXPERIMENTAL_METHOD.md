# Experimental Method

This draft compares three Transform-Load-Query (TLQ) control flows: a synchronous client that invokes Transform and Load sequentially over authenticated HTTP, S3 Events, and SQS (Joe's S3-to-SQS variant). The synchronous results are independently verified RDS observations. The S3 Events results are a published metrics export, not independently verified database correctness or live deployment evidence. Missing observations are marked **Pending**. We do not assume identical inputs, batch sizes, concurrency, instrumentation, or end-to-end boundaries across implementations.

## Workloads and correctness

Two workload sizes are included: nominal 10K and 100K. For the synchronous implementation, the frozen CSVs contain 9,998 and 99,998 data records, respectively. The expected totals are USD 1,987,117.96 and USD 15,186,617.30, with overall/state/hospital group counts of 1/51/5 and 1/56/136. Independent Python CSV/Decimal computation verifies every aggregate count and amount in the three Query responses while retaining original duplicate records. The exact 100K input's case-only hospital label variants are grouped according to the inspected case-insensitive collation; the offline verifier does not approximate general Unicode collation.

| Workload | Synchronous CSV SHA256 | Cross-implementation confirmation |
|---|---|---|
| 10K | `06827e230333fa29d4a28a254de38871c1199c70025711b8970a6c6fb2003fd0` | Pending: Joe's exact file hash and logical row count |
| 100K | `c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5` | Pending: Joe's exact file hash and logical row count |

The 100K synchronous hash was recorded before the run. The files match this project's historical validated workloads. An agreement to use the same workload is not evidence that each observed comparison run used byte-identical input. Correctness for Joe's S3/SQS runs requires the aggregate responses or equivalent independently checked database results; SAAF success rows alone do not establish correctness.

## Execution protocol and configuration

Each synchronous round invokes Prepare exactly once in the isolated `tcss562_sync_rds_v1` schema, then runs Transform -> client -> Load for each batch, followed by three serial Queries. Batch size is 200, actual client concurrency is 1, and Load is not automatically retried. Failure or uncertain submission/commit stops the round and preserves evidence. The 10K round has 50 pairs (49x200+198); the 100K round has 500 pairs (499x200+198). There is one measured RDS round at each of these scales; the earlier three 1K observations are separate validation runs, not repetitions of either larger workload.

The synchronous target is RDS MySQL Community 8.4.11, `db.m7g.xlarge` (4 vCPU, 16 GiB), Single-AZ, 20 GiB gp3, baseline 3,000 IOPS / 125 MiB/s, in `us-east-2`. The database is private and encrypted, with `default.mysql8.4` in-sync. All four Lambda functions use Java 21, x86_64, 512 MiB and a 30-second timeout. Reserved concurrency is Prepare=1, Load=2, Query=2, with Transform unreserved; these caps differ from the observed serial request schedule. Before/after code hashes, RevisionIds, safe configuration and database snapshots matched the validated deployment for both scales.

Earlier JDBC/TLS inspection recorded `utf8mb4` / `utf8mb4_0900_ai_ci`, UTC, global SQL mode `NO_ENGINE_SUBSTITUTION`, JDBC session mode `STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION`, and `VERIFY_IDENTITY`. These are prior inspection results with unchanged connection code/configuration, not new administrator JDBC inspections during each data round.

Joe's published S3 100K export contains 104 unique AWS request IDs: dispatcher=2, processor=1, loader=100, query=1. It does not supply a round ID, CSV hash, actual per-round memory, complete database configuration, or batch record counts. At the pinned source commit, dispatcher and processor declare output batches of 1,000 records, and loader timestamps overlap in the export. Consequently, concurrency is not treated as serial, but its configured limit remains Pending. Source constants and overlapping timestamps do not prove the complete deployed configuration. The two dispatcher rows are not automatically interpreted as two repetitions of the same 100K experiment.

## Measurement boundaries

The shared Transform-to-Load definition agreed with Joe is **T1 = conversion complete immediately before Transform returns JSON**, **T2 = corresponding Load handler entry as early as possible**, and **handoff = T2 - T1**, correlated by round/run ID and batch ID. Both endpoints use UTC epoch milliseconds. In the synchronous implementation, final T1 sampling occurs after response construction and the final response-envelope size check, immediately before return; T2 is the first epoch sample in Load's handler. Headers carry the timing metadata without changing business records or writing a timing table.

Synchronous function processing uses a monotonic timer from just inside handler entry to the final processing-header update before return, including business processing and response preparation. It excludes pre-handler initialization and later platform delivery/client evidence persistence. These are custom handler metrics, **not SAAF**. The handoff includes response delivery, client forwarding/signing, the next request's transfer and scheduling; it is not pure network delay or SQS waiting. Cross-environment clock error is unmeasured, and negative samples are retained rather than clamped.

The primary synchronous round timer starts at the client preparation-start marker and ends after final Query validation. It includes readiness/authentication, Prepare and serial client orchestration; CSV batching, control-plane snapshots and independent verification are excluded. A separate interval begins at Prepare HTTP start. Prepare's `preparationElapsedMs` is the monotonic interval around `preparer.prepare()`, not the entire handler; its HTTP round-trip duration is separate. The TLQ-only interval starts after successful Prepare and ends at the final Query validation marker.

Joe's pinned S3 source creates an Inspector in each handler; `startTime` is epoch milliseconds, `runtime` is a wall-clock delta sampled by `finish()`, and `endTime` is separately sampled immediately afterward. The recorder calls `finish()` **before** logging and database metric persistence. Thus this inspected source excludes those later metric writes from `runtime`; their actual overhead and correspondence to the observed deployed artifact remain Pending. Handler-side inspection work occurring before `finish()` is included. Query processing in that source includes aggregate retrieval and email sending, whereas the synchronous client issues three separate Query requests and does not establish an identical email boundary.

In the pinned source, `s3_latency_ms` is Inspector `startTime` minus the S3 event's `eventTime`, not the agreed Transform-completion T1. `total_pipeline_time_ms` is Query Inspector `endTime` minus the latest dispatcher `start_time` no later than Query start, selected from the metrics table by function name/time rather than a round ID. The published Query row reports 54,104 ms. It is not relabeled as the synchronous preparation-start-to-final-validation interval. Whether both round boundaries and CSVs can be aligned remains **Pending bilateral confirmation**.

## Sampling and evidence

Within-round samples are reported as N, Min, Max and Avg, without treating batches as independent experiment repetitions. The three synchronous Query invocations have different groupings, so their mean describes a query mix. The S3 export has one Query invocation and a different stage layout; its processor is not assumed to be one synchronous per-batch Transform equivalent. No confidence interval, controlled cold/warm split, or architecture-level speedup is inferred from these observations.

Synchronous evidence is indexed in [EXPERIMENT_NOTES.md](EXPERIMENT_NOTES.md), including raw `timing.jsonl`, exact aggregate responses, manifests, readiness/configuration readbacks and package hashes. The 10K source is `test-output/rds-followup-sequence-20261127-01/`; the 100K source is `test-output/rds-single-100k-20261127-01/`. Joe's published report/export and source interpretation are pinned in [PRELIMINARY_RESULTS.md](PRELIMINARY_RESULTS.md). A repository commit is source provenance, not proof of the artifact deployed for the exported invocation.

## Cost data to collect

No unverified monetary figures are included. A cost comparison requires a shared scope, billing period, region, currency, applicable pricing date, discount/credit treatment and allocation method. Collect:

- Lambda requests, configured memory/architecture, billed duration, initialization/provisioned-concurrency usage, retries and failed invocations for every stage, including preparation/dispatcher/processor/query.
- Database instance running time attributable to the experiment, storage allocation and retention, backup/snapshot use, purchased IOPS/throughput, and any relevant I/O or monitoring charges. Keep idle baseline and incremental workload cost separate.
- S3 PUT/GET/LIST and other requests, source/intermediate object sizes, storage duration and cleanup/retention for S3 Events and SQS workflows.
- SQS sends, receives (including empty receives), deletes, payload/billing units, retries, redrives and DLQ activity where applicable.
- CloudWatch log/metric ingestion, retention and queries; database metrics-table storage/write activity; network/NAT/VPC-endpoint/data-transfer usage where charged.
- Client-host and auxiliary-service usage, including email, if included in the common system boundary. Reconcile measured usage with billing exports and documented regional rates before calculating totals or cost per verified record.

Related Work citations and matched comparative runs are still Pending. This document adds no new test or resource operation.
