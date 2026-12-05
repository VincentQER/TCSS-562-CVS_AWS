"""Apply the explicitly approved single-key helper policy repair once."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'test-output' / ('helper-tag-repair-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
OUT.mkdir()
ENV = dict(os.environ, AWS_MAX_ATTEMPTS='1', AWS_PAGER='', AWS_CLI_AUTO_PROMPT='off')
ROLE = 'tcss562-sync-rds-admin-once-role'

def call(name, args):
    r = subprocess.run(['aws','--profile','tcss562-admin','--region','us-east-2','--no-cli-pager',*args,'--output','json'], env=ENV, capture_output=True, text=True, encoding='utf-8', timeout=120)
    (OUT / (name+'.stdout.json')).write_text(r.stdout)
    (OUT / (name+'.stderr.txt')).write_text(r.stderr)
    if r.returncode: raise SystemExit('Request failed; stop without retry: '+name)
    return json.loads(r.stdout) if r.stdout.strip() else {}

identity = call('identity',['sts','get-caller-identity'])
assert identity['Account']=='803964124311' and identity['Arn']=='arn:aws:iam::803964124311:user/tcss562-admin'
folder = ROOT / 'deployment/rds-mysql-alignment/admin-helper'
path = folder / 'runtime-policy-recovery.REVIEW.json'
assert hashlib.sha256(path.read_bytes()).hexdigest()=='6697bb490c2f54c8d84e5b2da4457e0767e16a2a68df1a359c2a2e7d5087e98b'
original=json.loads((folder/'runtime-policy.REVIEW.json').read_text())
approved=json.loads(path.read_text())
expected=json.loads(json.dumps(original))
c=next(s for s in expected['Statement'] if s['Sid']=='ReadOnlyThisAttemptAppSecrets')['Condition']['StringEquals']
c['aws:ResourceTag/InitializationId']=c.pop('secretsmanager:ResourceTag/InitializationId')
assert expected==approved
role=call('role',['iam','get-role','--role-name',ROLE])['Role']
assert role['RoleId']=='AROA3WL767SL56FR4VELB'
assert {t['Key']:t['Value'] for t in role['Tags']}=={'Project':'tcss562-sync','InitializationId':'0491946a-c634-4582-beea-20abdbbe6299'}
before=call('before',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
assert before==original, 'Unexpected current policy; stop before write.'
(OUT/'write-intent.json').write_text(json.dumps({'role':ROLE,'policy':'RdsAdminOnceRuntime','approvedSha256':hashlib.sha256(path.read_bytes()).hexdigest(),'automaticRetry':False},indent=2))
call('put',['iam','put-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime','--policy-document','file://'+str(path)])
after=call('after',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
assert after==approved
(OUT/'result.json').write_text(json.dumps({'status':'APPLIED_AND_READBACK_MATCHED','onlyChange':'ReadOnlyThisAttemptAppSecrets tag condition key','otherResourcesModified':False},indent=2))
print(OUT)
