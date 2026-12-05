"""Finalize saved follow-up evidence and existing progress documents; no AWS calls."""
import json
from pathlib import Path
from execute_rds_followups import OUT, BASE, ROOT, digest, load, require


def main():
    result = load(OUT / 'execution-summary.json')
    require(result['status'] == 'PASSED' and len(result['rounds']) == 3, 'COMPLETE_SEQUENCE_REQUIRED')
    require(not (ROOT / '.local-round.lock').exists(), 'UNRECONCILED_ROUND_LOCK')
    baseline = load(BASE / 'test-complete.json')
    rounds = [('Initial RDS 1K', Path(baseline['runDirectory']), BASE)]
    rounds += [(r['label'], Path(r['runDirectory']), OUT / r['label']) for r in result['rounds']]
    lines = ['# RDS follow-up validation results', '',
             'Two additional independent 1K rounds passed before one 10K round. No application code, package, IAM, Lambda configuration or RDS configuration changes were made. Each new round used exactly one Prepare, serial 200-record batches, and no Load retries. No larger test was started.', '',
             '| Run | Records | Amount USD | Overall/state/hospital groups | Round ms | Prepare handler ms |',
             '|---|---:|---:|---|---:|---:|']
    timing_lines = ['', 'All timing values below are milliseconds. Format: N; Min / Max / Avg.', '',
                    '| Run | Transform | Load | Query | Handoff | Missing / negative handoff |',
                    '|---|---|---|---|---|---|']
    def stat(value):
        return f"{value['sampleCount']}; {value['min']:.3f} / {value['max']:.3f} / {value['avg']:.3f}"
    summary_rows = []
    for label, directory, evidence in rounds:
        summary = load(directory / 'summary.json')
        comparison = load(evidence / 'timing-comparison.json')
        overall = load(directory / 'responses/query-overall.json')['results'][0]
        counts = [len(load(directory / ('responses/query-' + name + '.json'))['results']) for name in ('overall', 'state', 'hospital')]
        lines.append(f"| {label} | {overall['record_count']} | {overall['total_amount']} | {'/'.join(map(str, counts))} | {summary['roundPreparationThroughFinalQueryElapsedMs']:.3f} | {summary['preparationElapsedMs']:.3f} |")
        functions = comparison['functionProcessingMs']; handoff = comparison['handoffLatencyMs']
        require(handoff['missingOrInvalidCount'] == 0 and all(v['missingOrFailedCount'] == 0 for v in functions.values()), 'INCOMPLETE_TIMING')
        timing_lines.append('| ' + label + ' | ' + ' | '.join(stat(functions[k]) for k in ('transform', 'load', 'query')) + f" | {stat(handoff)} | {handoff['missingOrInvalidCount']} / {handoff['negativeCount']} |")
        summary_rows.append({'label': label, 'runId': summary['runId'], 'runDirectory': str(directory),
                             'records': overall['record_count'], 'amount': overall['total_amount'], 'groups': counts,
                             'timing': comparison, 'roundBoundaries': {k: v for k, v in summary.items() if k.endswith('ElapsedMs')},
                             'timingSha256': digest(directory / 'timing.jsonl')})
    lines += timing_lines
    lines += ['', '## Evidence and measurement limits', '',
              'Every run retains run.json, summary.json, metrics.jsonl, timing.jsonl, batch manifest, exact responses and readiness/configuration snapshots. Independent CSV Decimal verification checks every count and sum for every group, retaining original duplicate rows. The initial run is preserved separately; subsequent does not prove warm execution, and the 10K result is the first RDS 10K functional/timing probe, not a formal benchmark.', '',
              'Custom handler timestamps are NOT SAAF. Processing uses a monotonic clock; T1 before Transform response and T2 at Load entry use UTC epoch milliseconds. Handoff includes HTTP response, client forwarding/signing, request transfer and scheduling. Cross-environment clock skew is unmeasured; signed negative values are retained. Handler timing excludes later client evidence persistence and is not equivalent to SAAF metrics or total Lambda billed duration.', '',
              'Round time starts at client preparation-start and ends after final Query validation, including readiness/authentication and Prepare. Prepare handler and HTTP request times remain separate in original summaries. CSV batching, control-plane snapshots and independent verification are outside the round boundary. Original timing fields were not redefined.', '',
              'All four functions remained java21/x86_64, 512 MiB, timeout 30 seconds with unchanged code hashes and RevisionIds. Reserved concurrency: Prepare 1, Load 2, Query 2; Transform unreserved. Actual client concurrency was 1. RDS stayed available, MySQL 8.4.11, db.m7g.xlarge, Single-AZ, 20 GiB gp3, 3000 IOPS, 125 MiB/s; default.mysql8.4 in-sync. Each round includes before/after control-plane evidence. SQL/TLS session settings refer to the prior inspected configuration and unchanged connection code, not a new administrator JDBC inspection.', '',
              'Final table contents are from the successful 10K round. Old Aurora, Secrets, roles, deployment packages, helper logs and historical reports were not changed or removed. The earlier temporary helper remains deleted. No active local round lock remains; all submitted client and read-only requests completed.', '',
              'See results.json for complete run IDs, raw timing hashes, original duration fields and per-round configuration. evidence-sha256.json covers this sequence evidence.']
    (OUT / 'FINAL_REPORT.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (OUT / 'results.json').write_text(json.dumps({'status': 'PASSED', 'runs': summary_rows}, indent=2) + '\n', encoding='utf-8')
    note = ('## RDS subsequent two 1K and first 10K PASSED - 2026-11-27 UTC\n\n'
            'Current checkpoint: test-output/rds-followup-sequence-20261127-01/FINAL_REPORT.md and results.json. '
            'The original initial RDS 1K remains separate. Both authorized subsequent 1K rounds passed 998 records / USD14493.04 / all groups1/36/1. '
            'Only then the first RDS 10K passed 9998 / USD1987117.96 / all groups1/51/5. '
            'Each new round used Prepare exactly once, 200-record serial batches (5/5/50), no Load retry. '
            'Raw timing sample counts T/L/Q were5/5/3,5/5/3,50/50/3; handoff5,5,50, no missing or negative values. '
            'Independent CSV Decimal verification compared every group count and sum. '
            'All four deployed code hashes, RevisionIds, full safe function configuration, concurrency caps and RDS configuration matched the initial baseline before and after every round. '
            'No application code/package/configuration, IAM, network, Secret or database instance change. Only separate local orchestration/offline verification/report tooling was added. '
            'All original timing/configuration evidence and historical resources/reports retained. Final tables contain the 10K result; no larger or further round was launched. '
            'No active request or local round lock remains. Custom timestamps are not SAAF; clock skew unmeasured, subsequent does not prove warm execution.\n\n')
    for filename in ('HANDOFF.md', 'PROGRESS.md'):
        path = ROOT / 'deployment' / filename
        original = path.read_text(encoding='utf-8-sig')
        require('## RDS subsequent two 1K and first 10K PASSED' not in original, 'REPORT_ALREADY_RECORDED')
        title, rest = original.split('\n', 1)
        path.write_text(title + '\n\n' + note + rest.lstrip('\n'), encoding='utf-8')
    hashes = {str(p.relative_to(OUT)): digest(p) for p in OUT.rglob('*') if p.is_file() and p.name != 'evidence-sha256.json'}
    (OUT / 'evidence-sha256.json').write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8')
    print('Saved final report, raw evidence hashes and updated HANDOFF/PROGRESS.')


if __name__ == '__main__':
    main()
