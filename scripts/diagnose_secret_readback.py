"""Read-only metadata diagnosis; never retrieves secret values or invokes Lambda."""
import concurrent.futures
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'test-output' / ('rds-secret-readback-diagnostic-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
SECRET = 'arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/prepare-MiGVgc'
ROLE = 'tcss562-sync-rds-admin-once-role'
ENV = dict(os.environ, AWS_MAX_ATTEMPTS='1', AWS_PAGER='', AWS_CLI_AUTO_PROMPT='off')

def read(name, args, transform=None):
    result = subprocess.run(['aws', '--profile', 'tcss562-admin', '--region', 'us-east-2', '--no-cli-pager', '--cli-connect-timeout', '30', '--cli-read-timeout', '90', *args, '--output', 'json'], capture_output=True, text=True, encoding='utf-8', env=ENV, timeout=120)
    (OUT / (name + '.stderr.txt')).write_text(result.stderr, encoding='utf-8')
    value = json.loads(result.stdout) if result.returncode == 0 else {'exitCode': result.returncode}
    if transform and result.returncode == 0:
        value = transform(value)
    (OUT / (name + '.json')).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    print(name, result.returncode, flush=True)
    return value

def events(data):
    rows = []
    for entry in data.get('Events', []):
        e = json.loads(entry['CloudTrailEvent'])
        identity = e.get('userIdentity', {})
        issuer = identity.get('sessionContext', {}).get('sessionIssuer', {}).get('arn', '')
        if not issuer.endswith('/' + ROLE):
            continue
        # Do not retain raw events, request payloads, access key identifiers or error messages.
        row = {key: e.get(key) for key in ('eventTime', 'eventName', 'eventID', 'requestID', 'errorCode')}
        row['issuerArn'] = issuer
        row['secretId'] = (e.get('requestParameters') or {}).get('secretId')
        message = e.get('errorMessage') or ''
        row['denialCategory'] = 'NO_IDENTITY_POLICY_ALLOW' if 'no identity-based policy allows' in message else ('EXPLICIT_DENY' if 'explicit deny' in message.lower() else None)
        import re
        row['deniedResource'] = next(iter(re.findall(r'arn:aws:secretsmanager:[a-z0-9-]+:\d{12}:secret:[A-Za-z0-9/!_-]+', message)), None)
        row['errorMessageSha256'] = hashlib.sha256(e.get('errorMessage', '').encode()).hexdigest() if e.get('errorMessage') else None
        rows.append(row)
    return rows

def logs(data):
    return [{'timestamp': e['timestamp'], 'eventId': e.get('eventId'), 'message': e['message'] if e['message'].startswith(('START RequestId:', 'END RequestId:', 'REPORT RequestId:', 'INIT_START ', 'INIT_REPORT ')) else '[REDACTED; SHA256=' + hashlib.sha256(e['message'].encode()).hexdigest() + ']'} for e in data.get('events', [])]

def main():
    OUT.mkdir()
    identity = read('identity', ['sts', 'get-caller-identity'])
    if identity.get('Account') != '803964124311' or identity.get('Arn') != 'arn:aws:iam::803964124311:user/tcss562-admin':
        raise SystemExit('Identity mismatch; stopped.')
    jobs = [
        ('secret-metadata', ['secretsmanager', 'describe-secret', '--secret-id', SECRET], None),
        ('secret-versions', ['secretsmanager', 'list-secret-version-ids', '--secret-id', SECRET, '--include-deprecated'], None),
        ('secret-resource-policy', ['secretsmanager', 'get-resource-policy', '--secret-id', SECRET], None),
        ('helper-role', ['iam', 'get-role', '--role-name', ROLE], None),
        ('role-inline', ['iam', 'get-role-policy', '--role-name', ROLE, '--policy-name', 'RdsAdminOnceRuntime'], None),
        ('role-attached', ['iam', 'list-attached-role-policies', '--role-name', ROLE], None),
        ('endpoint', ['ec2', 'describe-vpc-endpoints', '--vpc-endpoint-ids', 'vpce-0af3bbbb027193da6'], None),
        ('logs', ['logs', 'filter-log-events', '--log-group-name', '/aws/lambda/tcss562-sync-rds-admin-once', '--start-time', '1795739100000', '--end-time', '1795739400000'], logs),
    ]
    for operation in ('DescribeSecret', 'GetSecretValue', 'CreateSecret'):
        jobs.append(('events-' + operation, ['cloudtrail', 'lookup-events', '--lookup-attributes', 'AttributeKey=EventName,AttributeValue=' + operation, '--start-time', '2026-11-27T00:25:00Z', '--end-time', '2026-11-27T00:30:00Z'], events))
    context = [{'ContextKeyName': key, 'ContextKeyValues': [value], 'ContextKeyType': 'string'} for key, value in [('aws:RequestedRegion', 'us-east-2'), ('secretsmanager:ResourceTag/InitializationId', '0491946a-c634-4582-beea-20abdbbe6299')]]
    context_path = OUT / 'simulation-context.json'
    context_path.write_text(json.dumps(context), encoding='utf-8')
    jobs.append(('simulation', ['iam', 'simulate-principal-policy', '--policy-source-arn', 'arn:aws:iam::803964124311:role/' + ROLE, '--action-names', 'secretsmanager:GetSecretValue', '--resource-arns', SECRET, '--context-entries', 'file://' + str(context_path)], None))
    jobs.append(('policy-validation', ['accessanalyzer', 'validate-policy', '--policy-document', 'file://' + str(ROOT / 'deployment/rds-mysql-alignment/admin-helper/runtime-policy.REVIEW.json'), '--policy-type', 'IDENTITY_POLICY'], None))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(read, *job) for job in jobs]
        for future in futures:
            future.result()
    (OUT / 'sha256.json').write_text(json.dumps({p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir()}, indent=2), encoding='utf-8')
    print(OUT)

if __name__ == '__main__':
    main()
