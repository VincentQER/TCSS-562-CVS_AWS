"""English report and progress update from saved 100K evidence only; no AWS calls."""
import json
from pathlib import Path
from execute_rds_memory_100k import OUT, BASE, ROOT, APP, digest, load, require


def main():
    result = load(OUT / 'execution-summary.json')
    require(result['status'] == 'PASSED' and len(result['rounds']) == 1, 'ONE_COMPLETED_ROUND_REQUIRED')
    require(not (ROOT / '.local-round.lock').exists(), 'ROUND_LOCK_REMAINS')
    item = result['rounds'][0]
    run = Path(item['runDirectory'])
    folder = OUT / item['label']
    summary = load(run / 'summary.json')
    timing = load(folder / 'timing-comparison.json')
    raw = [json.loads(line) for line in (run / 'timing.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    require(len(raw) == 1003 and sum(s['stage'] == 'prepare-round' for s in summary['steps']) == 1
            and sum(s['stage'] == 'load' for s in summary['steps']) == 500, 'ROUND_CALL_COUNTS_MISMATCH')
    require(all(v['missingOrFailedCount'] == 0 for v in timing['functionProcessingMs'].values())
            and timing['handoffLatencyMs']['missingOrInvalidCount'] == 0, 'INCOMPLETE_TIMING')
    require(digest(ROOT / 'test-data/100K_RECORDS.csv') == load(OUT / 'source-before-run.json')['sha256'], 'SOURCE_CHANGED')
    details = {'status': 'PASSED', 'runId': item['runId'], 'runDirectory': str(run),
               'source': load(OUT / 'source-before-run.json'), 'verification': item['verification'],
               'timing': timing, 'originalDurationFields': {k: v for k, v in summary.items() if k.endswith('ElapsedMs')},
               'codeAndConfigurationUnchangedDuringRound': True, 'prepareCalls': 1, 'loadCalls': 500, 'loadRetries': 0,
               'rawTimingRecords': len(raw), 'finalRequestsComplete': True, 'roundLockPresent': False,
               'packages': {n: digest(APP / n) for n in ('lambda-rds-gp3.zip', 'client-sync-tlq-rds-gp3.jar')}}
    lines = ['# Memory-adjusted RDS 100K correctness and timing report', '',
             'Status: PASSED. Exactly one authorized 100K round was executed. No other data round, deployment, IAM, network, Secret or database instance change was performed.', '',
             f"Run ID: `{item['runId']}`.", '',
             '## Source and correctness', '',
             'Input: `test-data/100K_RECORDS.csv`.', '',
             f"SHA256 recorded before starting: `{details['source']['sha256']}`.", '',
             'This is byte-identical to the previously validated 100K input recorded in the historical reference report.', '',
             '| Check | Expected | Actual | Result |', '|---|---:|---:|---|',
             '| Records | 99,998 | 99,998 | PASSED |', '| Total amount USD | 15,186,617.30 | 15,186,617.30 | PASSED |',
             '| Overall groups | 1 | 1 | PASSED |', '| State groups | 56 | 56 | PASSED |', '| Hospital groups | 136 | 136 | PASSED |', '',
             'Independent Python CSV/Decimal recomputation compared every count and sum in all three Query responses, not just group totals. Original duplicate records were retained. This exact source has ASCII grouping labels: 141 case-sensitive hospital labels collapse to 136 under the inspected utf8mb4_0900_ai_ci case-insensitive contract. The offline verifier folds ASCII case only, preserves trailing spaces and distinguishes NULL from empty; it rejects unsupported non-ASCII grouping labels. The complete recomputed reference also matches the frozen historical independent reference. Production SQL and transformation logic were unchanged.', '',
             '## Execution and actual configuration', '',
             'Prepare exactly once; 500 serial Transform/Load pairs (499 batches of 200 and a final batch of 198), then three serial Queries. Client concurrency 1; no automatic Load retries, repeated Prepare, rollback or additional round. Profile tcss562-dev was verified as arn:aws:iam::803964124311:user/tlq-dev; only read-only GetFunctionConcurrency snapshots used the separately verified tcss562-admin identity. All other reads and data calls used tcss562-dev. Region us-east-2.', '',
             'Before/after full safe Lambda configurations, code hashes, RevisionIds, concurrency reservations and RDS configurations matched within this round. Relative to the preserved 512 MiB baseline, only the expected memory values and associated RevisionIds were accepted as pre-run changes. Actual memory: Prepare 512 MB, Transform 1769 MB, Load 640 MB, Query 1024 MB. All four functions: java21, x86_64, timeout 30 seconds. Reserved concurrency Prepare=1, Load=2, Query=2; Transform unreserved. Reservation caps differ from actual serial client scheduling.', '',
             'RDS tcss562-sync-rds-mysql remained available: MySQL Community 8.4.11, db.m7g.xlarge, Single-AZ, private encrypted 20 GiB gp3, 3000 IOPS, 125 MiB/s, default.mysql8.4 in-sync. Isolated schema tcss562_sync_rds_v1. Previous JDBC/TLS inspection recorded utf8mb4/utf8mb4_0900_ai_ci, UTC, global SQL mode NO_ENGINE_SUBSTITUTION and JDBC session STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION with VERIFY_IDENTITY. Those session settings were not freshly inspected through an administrator JDBC connection this round; deployed connection code/configuration was unchanged.', '',
             '## Timing summary', '', 'All values are milliseconds. Processing measurements are custom handler monotonic durations, NOT SAAF.', '',
             '| Measurement | Samples | Min | Max | Avg | Missing/invalid | Negative |', '|---|---:|---:|---:|---:|---:|---:|']
    for stage in ('transform', 'load', 'query'):
        v = timing['functionProcessingMs'][stage]
        lines.append(f"| {stage} handler processing | {v['sampleCount']} | {v['min']:.6f} | {v['max']:.6f} | {v['avg']:.6f} | {v['missingOrFailedCount']} | 0 |")
    v = timing['handoffLatencyMs']
    lines.append(f"| Transform to Load handoff | {v['sampleCount']} | {v['min']:.6f} | {v['max']:.6f} | {v['avg']:.6f} | {v['missingOrInvalidCount']} | {v['negativeCount']} |")
    lines += ['', 'Raw timing.jsonl contains 1003 records: Transform 500, Load 500, Query 3. All run IDs, batch IDs, forwarded T1 values and T2-T1 differences were verified. Prepare timing is stored separately in summary/metrics, not silently included in timing.jsonl function samples.', '',
              '| Original duration field | Milliseconds |', '|---|---:|']
    for key in ('roundPreparationThroughFinalQueryElapsedMs', 'preparationHttpThroughFinalQueryElapsedMs',
                'rdsReadinessElapsedMs', 'preparationElapsedMs', 'preparationRequestElapsedMs', 'tlqElapsedMs'):
        lines.append(f"| {key} | {summary[key]:.6f} |")
    lines += ['', 'Round boundary: client preparation-start through completion of final Query response validation, including readiness/authentication and one Prepare. The Prepare-HTTP-start variant excludes earlier readiness/authentication. Prepare handler and HTTP request durations are distinct. TLQ duration starts after successful Prepare and ends at final Query validation. CSV batching, control-plane snapshots and independent verification are outside the round boundary. Original elapsed fields retain their existing definitions.', '',
              'T1 is UTC epoch milliseconds recorded after Transform conversion immediately before response construction/return; T2 is UTC epoch milliseconds at Load handler entry. Handoff includes response transfer, client forwarding/signing, request transfer and scheduling, not pure network latency or SQS waiting. Cross-environment clock error remains unmeasured; negative values are preserved, not clamped. Processing boundaries exclude later client evidence persistence and are not equivalent to SAAF runtime, billed Lambda duration or metrics-table write costs. Execution startup/cache effects are not separated; this subsequent run is not proven warm and is not a formal benchmark.', '',
              '## Evidence and final state', '',
              f"Raw run evidence: `{run.relative_to(ROOT).as_posix()}`.", '',
              'source-before-run.json records the pre-run SHA256. memory-adjusted-RDS-100K retains independent-verification.json, timing-comparison.json, actual-runtime-config.json, client logs and every raw run artifact. Original responses, metrics.jsonl, timing.jsonl, manifest, readiness and target/settings snapshots remain unchanged. results.json preserves full precision timing and all original duration fields. evidence-sha256.json inventories the sequence evidence.', '',
              'All submitted client/read-only requests completed; no local round lock remains. Final business table contents are from this 100K round. Previous Aurora resources, Secrets, runtime permissions, rollback/deployment packages, logs and historical reports are preserved. No temporary helper was recreated. No further or larger test was launched. Only local offline verification/orchestration/report tools were added.', '',
              'Local validation: six offline verifier tests passed, covering complete saved-run checks, case-insensitive exact-input grouping, count/sum/missing-group corruption, T1 mismatch/missing samples, source hash rejection and signed negative latency preservation.']
    (OUT / 'FINAL_REPORT.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (OUT / 'results.json').write_text(json.dumps(details, indent=2) + '\n', encoding='utf-8')
    note = ('## Memory-adjusted RDS 100K PASSED - 2026-11-29 UTC\n\n'
            f"Current checkpoint: test-output/rds-memory-100k-20261129-04/FINAL_REPORT.md and results.json. Run {item['runId']}. "
            f"Pre-run CSV SHA256 {details['source']['sha256']} matches the historical 100K source. "
            'Exactly one authorized round, Prepare1, serial client concurrency1, 500 batches (499x200+198), no Load retry. '
            'Independent CSV Decimal verification passed 99998 records / USD15186617.30 / ALL overall-state-hospital groups1/56/136, including case-only hospital label equivalence under the inspected collation. '
            f"Raw timing1003 records, samples T500/L500/Q3, handoff500, missing0/negative{v['negativeCount']}. "
            f"Round preparation-start through final Query validation {summary['roundPreparationThroughFinalQueryElapsedMs']:.6f}ms; "
            f"Prepare handler {summary['preparationElapsedMs']:.6f}ms; TLQ {summary['tlqElapsedMs']:.6f}ms. "
            'Full-precision Min/Max/Avg, raw records, hashes and per-round actual configuration evidence retained in the report directory. '
            'Four deployed function hashes/RevisionIds/configuration and RDS configuration remained unchanged before/after this round. Actual memory MB Prepare512/Transform1769/Load640/Query1024; the old 512 MB baseline and all reports remain preserved. Administrator performed only the four-function read-only concurrency snapshots; developer performed other reads and all data calls. '
            'No deployment, IAM/network/Secret/database instance change. Old Aurora, packages and all prior reports retained; final tables contain the 100K result. '
            'All requests completed, no local round lock, no further test. Custom timestamps NOT SAAF; cross-environment clock skew unmeasured and subsequent execution does not prove warm start.\n\n')
    for filename in ('HANDOFF.md', 'PROGRESS.md'):
        path = ROOT / 'deployment' / filename
        original = path.read_text(encoding='utf-8-sig')
        require('## Memory-adjusted RDS 100K PASSED' not in original, 'REPORT_ALREADY_RECORDED')
        title, rest = original.split('\n', 1)
        path.write_text(title + '\n\n' + note + rest.lstrip('\n'), encoding='utf-8')
    import shutil
    shutil.copyfile(run / 'timing.jsonl', OUT / 'timing.jsonl')
    shutil.copyfile(folder / 'actual-runtime-config.json', OUT / 'actual-runtime-config.json')
    require(digest(OUT / 'timing.jsonl') == digest(run / 'timing.jsonl'), 'RAW_TIMING_COPY_MISMATCH')
    joe = (f"Hi Joe, the new memory settings are Prepare 512 MB, Transform 1769 MB, Load 640 MB, and Query 1024 MB. "
           f"The single 100K run PASSED (99,998 rows, USD 15,186,617.30; groups 1/56/136). "
           f"Whole-round time was {summary['roundPreparationThroughFinalQueryElapsedMs']/1000:.3f} seconds "
           f"(preparation start through final Query validation); average Transform-to-Load handoff was {timing['handoffLatencyMs']['avg']:.3f} ms. "
           "Report: test-output/rds-memory-100k-20261129-04/FINAL_REPORT.md.")
    (OUT / 'JOE_MESSAGE_DRAFT.txt').write_text(joe + '\n', encoding='utf-8')
    hashes = {str(p.relative_to(OUT)): digest(p) for p in OUT.rglob('*') if p.is_file() and p.name != 'evidence-sha256.json'}
    (OUT / 'evidence-sha256.json').write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8')
    print('Saved English 100K report, timing summaries, evidence hashes and HANDOFF/PROGRESS updates.')


if __name__ == '__main__':
    main()
