"""Authorized exactly one 100K round; immutable deployments, no retries."""
import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys
from execute_rds_recovery import Recovery
from execute_rds_release import ROOT, APP, REGION, EXPECTED, digest, load, require
from export_timing_comparison import export
import verify_timing_100k

BASE = ROOT / 'test-output/rds-helper-refresh-execution-20261127-01'
OUT = ROOT / 'test-output/rds-memory-100k-20261129-04'


class Followups(Recovery):
    def aws(self, name, arguments, write=False, absent=(), profile='tcss562-dev'):
        require(not write, 'READ_ONLY_CONTROL_PLANE_REQUIRED')
        concurrency = arguments[:2] == ['lambda', 'get-function-concurrency']
        if concurrency:
            require(arguments[2:] in [['--function-name', 'tcss562-sync-' + suffix]
                    for suffix in ('prepare-round', 'transform', 'load', 'query')], 'CONCURRENCY_FUNCTION_SCOPE_MISMATCH')
            profile = 'tcss562-admin'
        require(profile == 'tcss562-dev' or concurrency or
                (arguments == ['sts', 'get-caller-identity'] and profile == 'tcss562-admin'), 'PROFILE_SCOPE_MISMATCH')
        return super().aws(name, arguments, write=False, absent=absent, profile=profile)

    def checkpoint(self, label):
        snapshot = self.actual_configuration(label)
        expected = load(BASE / 'actual-configuration-after.json')
        require(snapshot['database'] == expected['database'], 'BASELINE_DATABASE_DRIFT_STOP')
        memories = {'prepare-round': 512, 'transform': 1769, 'load': 640, 'query': 1024}
        full = {}
        for suffix, memory in memories.items():
            actual = self.function('tcss562-sync-' + suffix)
            baseline = load(BASE / ('deployed-' + suffix + '.json'))
            require(actual['MemorySize'] == memory, 'EXPECTED_MEMORY_MISMATCH_' + suffix)
            allowed = {'MemorySize', 'RevisionId'}
            require({k:v for k,v in actual.items() if k not in allowed} ==
                    {k:v for k,v in baseline.items() if k not in allowed}, 'FUNCTION_BASELINE_DRIFT_' + suffix)
            old = expected['functions'][suffix]
            require({k:v for k,v in snapshot['functions'][suffix].items() if k not in allowed} ==
                    {k:v for k,v in old.items() if k not in allowed}, 'FUNCTION_RUNTIME_DRIFT_' + suffix)
            full[suffix] = actual
        if hasattr(self, 'round_before'):
            require(full == self.full_before and snapshot['database'] == self.round_before['database'] and
                    snapshot['functions'] == self.round_before['functions'], 'ROUND_CONFIGURATION_DRIFT_STOP')
        else:
            self.round_before, self.full_before = snapshot, full
            self.save('accepted-round-configuration.json', {'snapshot':snapshot, 'fullFunctions':full,
                      'expectedMemoryMB':memories, 'changesApplied':False})
        return snapshot

    def execute(self):
        self.identity('tcss562-dev', 'tlq-dev')
        self.identity('tcss562-admin', 'tcss562-admin')
        self.save('concurrency-evidence-scope.json', {'profile':'tcss562-admin', 'region':REGION, 'readOnly':True, 'functions':['tcss562-sync-' + suffix for suffix in ('prepare-round','transform','load','query')], 'consumer':'actual_configuration before and after round', 'dataPlaneProfile':'tcss562-dev', 'liveDevConcurrencyReadRequired':False})
        require(not (ROOT / '.local-round.lock').exists(), 'EXISTING_ROUND_LOCK_STOP')
        for filename in ('client-sync-tlq-rds-gp3.jar', 'lambda-rds-gp3.zip'):
            require(digest(APP / filename) == EXPECTED[filename], 'IMMUTABLE_PACKAGE_HASH_MISMATCH')
        references = {'100K': verify_timing_100k.source_reference(ROOT / 'test-data/100K_RECORDS.csv')}
        self.save('source-before-run.json', {'file': 'test-data/100K_RECORDS.csv', 'sha256': digest(ROOT / 'test-data/100K_RECORDS.csv'), 'historicalOracleSha256': verify_timing_100k.ORACLE_SHA256, 'expectedRecords': 99998, 'expectedAmount': '15186617.30', 'groups': [1, 56, 136], 'referencePrecheck': 'PASSED', 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}, exclusive=True)
        self.save('scope.json', {'order': ['memory-adjusted-RDS-100K'],
                  'baseline': str(BASE), 'clientConcurrency': 1, 'batchSize': 200,
                  'automaticRetries': False, 'codeAndConfigurationChanges': False})
        results = []
        for label, size in [('memory-adjusted-RDS-100K', '100K')]:
            self.phase = label
            before = self.checkpoint(label + '-before')
            require(digest(ROOT / 'test-data/100K_RECORDS.csv') == verify_timing_100k.CSV_SHA256, 'SOURCE_CHANGED_BEFORE_RUN')
            require(not (ROOT / '.local-round.lock').exists(), 'EXISTING_ROUND_LOCK_STOP')
            folder = self.out / label
            folder.mkdir()
            for filename in ('rds-target.json', 'rds-settings.json', 'settings-approval-scope.json'):
                shutil.copyfile(BASE / filename, folder / filename)
            target = load(folder / 'rds-target.json')
            args = ['C:/Program Files/Git/bin/bash.exe', str(ROOT / 'scripts/tlq-round.sh'),
                    '--database-profile', 'rds-mysql-v1', '--rds-target-file', (folder / 'rds-target.json').as_posix(),
                    '--rds-settings-file', (folder / 'rds-settings.json').as_posix(),
                    '--csv', (ROOT / ('test-data/' + size + '_RECORDS.csv')).as_posix(),
                    '--batch-size', '200', '--auth', 'aws-iam', '--profile', 'tcss562-dev', '--region', REGION,
                    '--timeout-seconds', '60', '--jar', (APP / 'client-sync-tlq-rds-gp3.jar').as_posix(),
                    '--output-root', (folder / 'runs').as_posix()]
            for stage in ('prepare-round', 'transform', 'load', 'query'):
                args += ['--' + ('prepare' if stage == 'prepare-round' else stage) + '-url', target['functions'][stage]['url']]
            self.save(label + '-submitted-once.json', {'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      'output': str(folder), 'noRepeat': True}, exclusive=True)
            print('START SINGLE ROUND ' + label, flush=True)
            process = subprocess.run(args, cwd=ROOT, env=dict(self.process_env, TLQ_PYTHON=sys.executable),
                                     capture_output=True, text=True, encoding='utf-8', errors='replace')
            (folder / 'client.stdout.log').write_text(process.stdout, encoding='utf-8')
            (folder / 'client.stderr.log').write_text(process.stderr, encoding='utf-8')
            require(process.returncode == 0, 'ROUND_FAILED_STOP_NO_RETRY_PRESERVE_LOCK')
            runs = list((folder / 'runs').glob('run-*'))
            require(len(runs) == 1, 'UNEXPECTED_RUN_COUNT')
            run = runs[0]
            verifier = verify_timing_100k
            verification = verifier.verify_run(run, references[size], require_rds=True)
            require(verification['runId'] not in [r['runId'] for r in results], 'DUPLICATE_RUN_ID')
            (folder / 'independent-verification.json').write_text(json.dumps(dict(verification, status='PASSED'), indent=2) + '\n', encoding='utf-8')
            after = self.checkpoint(label + '-after')
            runtime = {'runId': verification['runId'], 'capturedBeforeUtc': before['utc'], 'capturedAfterUtc': after['utc'],
                       'clientConcurrency': 1, 'functions': {k: {'before': before['functions'][k], 'after': after['functions'][k]} for k in before['functions']},
                       'database': {'before': before['database'], 'after': after['database']}}
            config_path = folder / 'actual-runtime-config.json'
            config_path.write_text(json.dumps(runtime, indent=2) + '\n', encoding='utf-8')
            comparison = export(run, config_path)
            (folder / 'timing-comparison.json').write_text(json.dumps(comparison, indent=2) + '\n', encoding='utf-8')
            results.append({'label': label, 'size': size, 'runId': verification['runId'], 'runDirectory': str(run),
                            'verification': verification, 'configurationUnchanged': True})
            self.save('completed-rounds.json', results)
            print('PASSED ' + label + ': correctness, timing, unchanged configuration', flush=True)
        self.save('execution-summary.json', {'status': 'PASSED', 'rounds': results, 'noFurtherRounds': True})


def main():
    require(not OUT.exists(), 'EXISTING_SEQUENCE_STOP_NO_REPLAY')
    sequence = Followups(OUT)
    try:
        sequence.execute()
        return 0
    except Exception as error:
        sequence.save('STOP.json', {'status': 'STOPPED', 'phase': getattr(sequence, 'phase', 'preflight'),
                      'errorType': type(error).__name__, 'error': str(error) if isinstance(error, (RuntimeError, ValueError)) else 'LOCAL_EXECUTION_ERROR',
                      'noRetryNoRollback': True})
        print('STOPPED; preserve all evidence and any round lock. No further rounds.', flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())


