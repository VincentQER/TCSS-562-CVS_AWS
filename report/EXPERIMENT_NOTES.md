# Experiment Notes for the Final Report

Experiment date: November 26, 2026 (America/Los_Angeles); November 27, 2026 in the UTC evidence records.

These notes consolidate existing reports and saved measurements. Preparing this document did not invoke AWS, start a test, change deployed code/configuration, or copy credentials or raw payment records. Paths below are relative to the repository root; Markdown links resolve from this directory.

## Verified work completed

The synchronous Transform -> client -> Load -> Query implementation was deployed and validated against the new RDS MySQL environment. The authorized recovery verified the three persisted application Secrets inside the temporary helper, initialized the isolated database/accounts/grants, deployed the reviewed four-function package, and completed the initial 1K validation. Ownership-scoped cleanup removed the temporary helper and its temporary permissions while preserving application Secrets, required runtime permissions, old Aurora resources, deployment/rollback packages, logs, and historical reports.

Subsequent tests used the unchanged deployment and configuration. Each round called Prepare once, ran Transform/Load batches serially, and then issued three serial Queries. No Load was automatically retried.

| RDS run | Records | Total USD | Overall/state/hospital groups | Round elapsed ms | Status |
|---|---:|---:|---|---:|---|
| Initial 1K | 998 | 14,493.04 | 1/36/1 | 66,227.369 | PASSED |
| Subsequent 1K #2 | 998 | 14,493.04 | 1/36/1 | 65,786.698 | PASSED |
| Subsequent 1K #3 | 998 | 14,493.04 | 1/36/1 | 47,730.919 | PASSED |
| First RDS 10K | 9,998 | 1,987,117.96 | 1/51/5 | 283,579.424 | PASSED |
| First RDS 100K | 99,998 | 15,186,617.30 | 1/56/136 | 2,972,741.540 | PASSED |

Each correctness result includes independent checks of every group count and sum. The 100K measurement is **one round**, not an average over repeated 100K experiments. Its 500 Transform/Load samples are batches within that round, not 500 independent experiment repetitions. Earlier and subsequent runs remain distinguishable; subsequent execution does not establish a warm-start condition.

Primary sources: [HANDOFF](../deployment/HANDOFF.md), [PROGRESS](../deployment/PROGRESS.md), [initial RDS release report](../test-output/rds-helper-refresh-execution-20261127-01/FINAL_REPORT.md), [follow-up 1K/10K report](../test-output/rds-followup-sequence-20261127-01/FINAL_REPORT.md), and [100K report](../test-output/rds-single-100k-20261127-01/FINAL_REPORT.md). The newest dated checkpoints supersede historical paused/not-deployed notes; historical evidence is preserved.

## 100K source, execution, and correctness

- Run ID: `run-20261127T052845Z-20305044639f483d811fb3057e9fab65`.
- Input: `test-data/100K_RECORDS.csv`.
- SHA256 recorded before starting: `c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5`.
- The hash matches the previously validated 100K CSV. Use this hash to confirm Joe's comparison input; identical bytes in Joe's actual run have not been independently observed here.
- Exactly one Prepare, 500 serial Transform/Load pairs, and three Queries: overall, state, hospital.
- Batch size: 200; 499 full batches and a final batch of 198. Client concurrency: 1. No Load retries, repeated Prepare, or additional data round.
- Independent Python CSV/Decimal recomputation passed **99,998 records, USD 15,186,617.30, and all 1/56/136 groups**, comparing each group's count and amount, not merely the number of groups. Original duplicate rows were retained.
- The exact CSV contains ASCII grouping labels. Its 141 case-sensitive hospital labels form 136 groups under the inspected case-insensitive `utf8mb4_0900_ai_ci` contract. The independent verifier folds ASCII case, preserves trailing spaces, distinguishes NULL from empty strings, and rejects unsupported non-ASCII labels. The recomputed aggregates also match the frozen historical independent reference. Production SQL was unchanged.

The final recorded table contents belong to this 100K round. No request or local round lock remained at completion. These are recorded completion facts, not a fresh live-state inspection performed for these notes.

## Actual configuration and deployment provenance

Before/after readbacks matched the validated baseline for all four functions, including full safe configuration, code hashes, RevisionIds, and reserved concurrency. The RDS configuration also matched before and after the 100K round.

| Setting | Verified configuration |
|---|---|
| AWS region | `us-east-2` |
| Database | RDS MySQL Community 8.4.11; `tcss562-sync-rds-mysql` |
| Instance | `db.m7g.xlarge`, 4 vCPU, 16 GiB; Single-AZ |
| Storage | 20 GiB gp3; 3,000 IOPS; 125 MiB/s |
| Access/storage protection | Private; encrypted |
| Parameter group | `default.mysql8.4`, in-sync |
| Isolated schema | `tcss562_sync_rds_v1` |
| Lambda runtime, architecture | Java 21; `x86_64` |
| Lambda memory and timeout | All four functions: 512 MiB; 30 seconds |
| Reserved concurrency | Prepare 1; Load 2; Query 2; Transform unreserved |
| Observed client scheduling | One serial request at a time; reservation caps are not actual concurrency |
| Database status in snapshots | `available` |

Previous JDBC/TLS inspection established `utf8mb4` / `utf8mb4_0900_ai_ci`, UTC, global SQL mode `NO_ENGINE_SUBSTITUTION`, JDBC session SQL mode `STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION`, and certificate/hostname verification through `VERIFY_IDENTITY`. This was not a fresh administrator JDBC parameter inspection during the 100K round. The deployed connection code and configuration were unchanged.

Deployment identity:

- Lambda ZIP SHA256: `9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a`.
- All four cloud functions' Base64 `CodeSha256`: `lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=`.
- Client JAR SHA256: `0cf418ac31ebb90b1f4031e5889174499410445cdb8210bf9c93633e061f6bed`.
- Existing package directory: `test-output/rds-adapted-local-20261126/package/`.
- Per-function RevisionIds and before/after memory/runtime/concurrency/database snapshots: `test-output/rds-single-100k-20261127-01/first-RDS-100K/actual-runtime-config.json`.
- Snapshot times: `2026-11-27T05:28:40.947054+00:00` and `2026-11-27T06:18:31.389809+00:00`. These bound the configuration observation window; they are not the round timer boundaries.

Old Aurora results must remain labeled Aurora; they are not performance results for this RDS configuration. Agreement on target configuration does not prove Joe's actual deployed configuration or invocation memory matched this run.

## Agreed T1/T2 definition and measurement boundaries

The definition agreed with Joe is:

1. **T1:** Transform has finished conversion and is about to return JSON to the client.
2. **T2:** Entry to the corresponding Load handler, recorded as early as possible.
3. **`handoffLatencyMs = T2 - T1`**, associated using round/run ID and batch ID.

The implemented T1 is refreshed after the final response-envelope size check immediately before `HandlerTiming.measure` returns. The JSON body is already produced; AWS platform response serialization/transmission follows. T2 is the first epoch-clock sample in `LoadUrlHandler.handleRequest`, before the monotonic processing timer and request processing. T1 travels in response/request headers, retaining the business payload format; timing is not written to a business table.

Both endpoints use UTC epoch milliseconds (`System.currentTimeMillis()`). Function processing uses monotonic `System.nanoTime()` deltas; client round intervals use monotonic `time.perf_counter_ns()`. T1/T2 span different execution environments, whose clock error is unmeasured. Negative differences must be retained, never clamped to zero.

Handoff includes Transform response transmission, client forwarding/signing and local work before the next request, Load request transmission, and platform scheduling before handler entry. It is **not pure network latency or SQS waiting time**. Agreement on this definition does not yet verify Joe's currently deployed instrumentation boundaries.

## 100K function and handoff timing

All values are milliseconds; the summary includes successful measured invocations. These are **custom handler metrics, not SAAF**.

| Measurement | Samples | Min | Max | Avg | Missing/invalid | Negative |
|---|---:|---:|---:|---:|---:|---:|
| Transform processing | 500 | 46.433298 | 560.217007 | 82.879065 | 0 | 0 |
| Load processing | 500 | 557.423625 | 6857.282283 | 641.351630 | 0 | 0 |
| Query processing | 3 | 531.765428 | 5702.368573 | 2294.359393 | 0 | 0 |
| Transform-to-Load handoff | 500 | 2424.000000 | 6027.000000 | 3320.142000 | 0 | 0 |

Processing starts at the monotonic sample just inside each handler, immediately after the epoch entry timestamp. It ends at the final processing-header update in `HandlerTiming.measure`, after request/business processing and response construction (including response-budget checks where configured), just before return. Load includes the database operation and commit acknowledgment path; Query includes its database query and response construction. These durations exclude pre-handler platform initialization and later platform response delivery/client evidence persistence. They are not complete billed Lambda durations.

There are **1,003 raw timing records**: Transform 500, Load 500, Query 3. All run IDs, batch IDs, forwarded T1 values, T2-T1 calculations, sample counts, and Min/Max/Avg were verified. Prepare is separate and is not included in these 1,003 samples. The three Query samples are different query shapes, not three repetitions of one identical query; averaging them is descriptive of this round's query mix.

## 100K round and preparation timing

Each row below is one interval from this single round, not a cross-round average. Original field names and meanings are retained.

| Field | Samples | Milliseconds | Start -> end |
|---|---:|---:|---|
| `roundPreparationThroughFinalQueryElapsedMs` | 1 | 2,972,741.540000 | Client preparation-start marker -> final Query validation complete / TLQ-end marker |
| `preparationHttpThroughFinalQueryElapsedMs` | 1 | 2,962,594.751000 | Prepare HTTP request start -> same final TLQ-end marker |
| `rdsReadinessElapsedMs` | 1 | 8,823.114000 | RDS client readiness inspection start -> successful readiness completion |
| `preparationElapsedMs` | 1 | 5,969.690606 | Immediately before `preparer.prepare()` -> its successful return, before Prepare response serialization |
| `preparationRequestElapsedMs` | 1 | 7,555.780000 | Prepare HTTP request start -> response receipt, as measured by the client |
| `tlqElapsedMs` | 1 | 2,954,902.889000 | Post-successful-Prepare TLQ-start marker -> final Query validation complete / TLQ-end marker |

The main round interval is **2,972.741540 seconds (49 minutes 32.741540 seconds)**. It includes readiness/authentication, Prepare, serial application requests, and intervening client orchestration. CSV batching, control-plane before/after snapshots, and later independent verification are outside this interval. The HTTP-start variant excludes readiness/authentication before Prepare HTTP starts.

Boundary clarification for Final Report writing: the existing 100K report informally calls the Prepare value a handler duration. Source inspection shows that `preparationElapsedMs` comes from response `ddlElapsedMs` and surrounds `preparer.prepare()` only. It excludes earlier handler validation and later response serialization, so describe it as the **server preparation operation**, not a complete Prepare handler duration. Likewise, T1 is finally refreshed after response construction/budget checking, immediately before return. This clarification does not alter saved measurements or historical reports.

Boundary sources: `src/main/java/edu/uw/tcss562/tlq/HandlerTiming.java`, `TransformUrlHandler.java`, `LoadUrlHandler.java`, `QueryUrlHandler.java`, `RoundPrepareUrlHandler.java`, and `scripts/tlq_client.py`.

## Evidence map

100K evidence root: `test-output/rds-single-100k-20261127-01/`.

100K raw run root: `test-output/rds-single-100k-20261127-01/first-RDS-100K/runs/run-20261127T052845Z-20305044639f483d811fb3057e9fab65/`.

| Evidence | Path relative to the indicated root |
|---|---|
| Human-readable report | Evidence root: `FINAL_REPORT.md` |
| Full-precision results and original duration fields | Evidence root: `results.json` |
| Pre-run input hash and expected totals | Evidence root: `source-before-run.json` |
| Execution completion and single-run scope | Evidence root: `execution-summary.json`, `scope.json` |
| Hash inventory | Evidence root: `evidence-sha256.json` (2,148 files verified at completion) |
| Before/after readbacks and safe request receipts | Evidence root: `actual-configuration-first-RDS-100K-before.json`, `actual-configuration-first-RDS-100K-after.json`, numbered request/receipt files |
| Independent all-group verification | Evidence root: `first-RDS-100K/independent-verification.json` |
| Timing statistics/configuration envelope | Evidence root: `first-RDS-100K/timing-comparison.json`, `first-RDS-100K/actual-runtime-config.json` |
| Original timing samples | Raw run root: `timing.jsonl` |
| Client step lifecycle and summary | Raw run root: `metrics.jsonl`, `summary.json`, `run.json` |
| Exact Query aggregate responses | Raw run root: `responses/query-overall.json`, `responses/query-state.json`, `responses/query-hospital.json` |
| Batch counts and database provenance | Raw run root: `batches/manifest.json`, `rds-readiness.json`, `rds-target.json`, `rds-settings.json` |

Raw `timing.jsonl` SHA256: `ae6d9c302179bc07f879612fd23032d7685eeec4c2e7684aed08138b80a1284b`.

Independent verifier: `scripts/verify_timing_100k.py`; six offline tests passed before execution. The frozen historical independent reference is `test-output/ohio-v2-100k-functional-579e4804-c950-44c3-8672-da5d58349dc7/runs/run-20261114T072934Z-117ee3ce85d340939c9a5914ade5f02c/reference-verification.json`, SHA256 `a9178f1d06a43407afd50607b8d426887bdb41ead8efcdfc3f58609549be83d7`. It supports source/correctness provenance, not current RDS performance.

## Pending material and limits on claims

Documentation addendum: Joe's uploaded S3 Events 100K summary and 104-row SAAF export have now been read at repository commit `de827fe859ddaddfaecd469de1395ed24fa5aa73`. [PRELIMINARY_RESULTS.md](PRELIMINARY_RESULTS.md) records the published values and source provenance. This adds source-reported data, not a matched correctness/configuration/boundary validation. The original pending comparisons below still apply; absence of all S3 metrics should no longer be inferred. [EXPERIMENTAL_METHOD.md](EXPERIMENTAL_METHOD.md) drafts the method and cost-data collection requirements. No new test was run.

- **Joe's same-scale control:** obtain the corresponding 100K input hash, complete results, raw metrics, exact deployment/actual per-round configuration, and timing boundaries. His reported larger S3/SQS run does not supply a matched 100K control. Do not calculate a speedup or claim one architecture wins from the current evidence.
- **SAAF comparability:** Joe has stated that his current implementation uses `startTime`; findings about `initializationTime` in an older inspected commit do not establish current deployed behavior. Confirm units, sampling positions, initialization inclusion, `runtime`/`end_time` boundaries, and whether metrics logging/database INSERT time falls inside each value. Our handler metrics exclude subsequent client evidence writes; our round time can include client work between requests. Do not equate similarly named columns or custom timings with SAAF metrics. No SAAF integration or metrics table was added here.
- **Repeated 100K measurements/statistical analysis:** not available. There is one RDS 100K result. No between-round variance, confidence interval, controlled cold/warm split, or formal benchmark claim is supported. Per-batch Min/Max/Avg describe within-round observations only.
- **Clock uncertainty:** no measured cross-environment clock-offset bound. The 500 observed handoffs have no missing or negative values, but that does not prove synchronized clocks or pure network delay.
- **Cost comparison:** pending measured/billed usage, cost boundaries, and matched regional pricing/assumptions for both designs, including database uptime and any S3/SQS, logging, metrics persistence, and data-transfer costs. Existing configuration/price estimates are not observed per-run cost results.
- **Related Work:** citations and bibliographic verification are pending. No literature search or invented references are included in these notes.
- **Reproducibility gaps:** Joe's actual database parameters, memory and runtime settings require evidence for his comparison round. An agreed target, JDBC template, or memory value in a shared document is not proof of its actual deployment.

The verified contribution available for the Final Report is a correctness-checked synchronous RDS implementation, preserved deployment/configuration provenance, explicitly defined custom timing, and one fully recorded 100K observation. Comparative performance, cost, and literature conclusions remain to be completed.
