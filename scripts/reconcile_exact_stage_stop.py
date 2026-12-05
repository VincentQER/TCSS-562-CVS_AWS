"""Read-only metadata/events after exact staged recovery STOP; no invocation or value reads."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import re
import diagnose_secret_readback as diag
import prepare_exact_secret_policy as exact

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output'/('exact-stage-stop-reconciliation-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))

def events(data):
    rows=[]
    for entry in data.get('Events',[]):
        e=json.loads(entry['CloudTrailEvent']); identity=e.get('userIdentity') or {}
        if identity.get('sessionContext',{}).get('sessionIssuer',{}).get('arn')!='arn:aws:iam::803964124311:role/'+diag.ROLE: continue
        p=e.get('requestParameters') or {}; msg=e.get('errorMessage') or ''
        row={k:e.get(k) for k in ('eventName','eventTime','eventID','requestID','errorCode','vpcEndpointId')}
        row.update(secretId=p.get('secretId'),versionId=p.get('versionId'),versionStage=p.get('versionStage'),
            denialCategory='NO_IDENTITY_POLICY_ALLOW' if 'no identity-based policy allows' in msg else None,
            deniedResourceToken=next(iter(re.findall(r'on resource: ([A-Za-z0-9:/!_?*.-]+)',msg)),None))
        rows.append(row)
    return rows

def main():
    OUT.mkdir(); diag.OUT=OUT
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin' or identity.get('Account')!='803964124311': raise SystemExit('Wrong identity')
    jobs=[('query-absence',['secretsmanager','describe-secret','--secret-id','tcss562-sync/rds-v1/query'],None),
        ('policy-current',['iam','get-role-policy','--role-name',diag.ROLE,'--policy-name','RdsAdminOnceRuntime'],None),
        ('endpoint',['ec2','describe-vpc-endpoints','--vpc-endpoint-ids','vpce-0af3bbbb027193da6'],None),
        ('helper-state',['lambda','get-function-configuration','--function-name','tcss562-sync-rds-admin-once','--query','{CodeSha256:CodeSha256,RevisionId:RevisionId,State:State,LastUpdateStatus:LastUpdateStatus}'],None),
        ('rds-state',['rds','describe-db-instances','--db-instance-identifier','tcss562-sync-rds-mysql','--query','DBInstances[0].{Status:DBInstanceStatus,Engine:Engine,Version:EngineVersion,Class:DBInstanceClass,GiB:AllocatedStorage,Storage:StorageType,Iops:Iops,Throughput:StorageThroughput,MultiAZ:MultiAZ,Public:PubliclyAccessible,Pending:PendingModifiedValues}'],None)]
    for role,(arn,version) in exact.PINS.items(): jobs.append((role+'-metadata',['secretsmanager','describe-secret','--secret-id',arn],None))
    for action in ('DescribeSecret','GetSecretValue','CreateSecret'):
        jobs.append(('events-'+action,['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue='+action,
            '--start-time','2026-11-27T04:04:00Z','--end-time','2026-11-27T04:08:00Z'],events))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(diag.read,*job) for job in jobs]
        for f in futures: f.result()
    (OUT/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()},indent=2))
    print(OUT)

if __name__=='__main__': main()
