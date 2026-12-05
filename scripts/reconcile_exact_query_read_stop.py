"""Read-only Query exact-read failure evidence. No values, invocation, DDL or mutation."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
from reconcile_exact_stage_stop import events
import diagnose_secret_readback as diag
import prepare_exact_secret_policy as exact

ROOT=Path(__file__).resolve().parents[1]
EXECUTION=ROOT/'test-output/rds-metadata-continuation-20261127-01'
def main():
    out=ROOT/'test-output'/('query-exact-read-reconciliation-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')); out.mkdir(); diag.OUT=out
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin' or identity.get('Account')!='803964124311': raise SystemExit('Wrong identity')
    result=json.loads((EXECUTION/'stageQuerySecret-response.json').read_text()); query_arn=result['queryCreatedArn']; query_version=result['queryCreatedVersionId']
    pins=dict(exact.PINS,query=(query_arn,query_version))
    jobs=[('helper-role',['iam','get-role','--role-name',diag.ROLE],None),
        ('policy-current',['iam','get-role-policy','--role-name',diag.ROLE,'--policy-name','RdsAdminOnceRuntime'],None),
        ('inline-names',['iam','list-role-policies','--role-name',diag.ROLE],None),
        ('attached',['iam','list-attached-role-policies','--role-name',diag.ROLE],None),
        ('endpoint',['ec2','describe-vpc-endpoints','--vpc-endpoint-ids','vpce-0af3bbbb027193da6'],None),
        ('helper-state',['lambda','get-function-configuration','--function-name','tcss562-sync-rds-admin-once','--query','{CodeSha256:CodeSha256,RevisionId:RevisionId,State:State,LastUpdateStatus:LastUpdateStatus}'],None),
        ('rds-state',['rds','describe-db-instances','--db-instance-identifier','tcss562-sync-rds-mysql','--query','DBInstances[0].{Status:DBInstanceStatus,Engine:Engine,Version:EngineVersion,Class:DBInstanceClass,GiB:AllocatedStorage,Storage:StorageType,Iops:Iops,Throughput:StorageThroughput,MultiAZ:MultiAZ,Public:PubliclyAccessible,Pending:PendingModifiedValues}'],None),
        ('query-versions',['secretsmanager','list-secret-version-ids','--secret-id',query_arn,'--include-deprecated'],None),
        ('query-resource-policy',['secretsmanager','get-resource-policy','--secret-id',query_arn],None)]
    for role,(arn,version) in pins.items(): jobs.append((role+'-metadata',['secretsmanager','describe-secret','--secret-id',arn],None))
    for action in ('GetSecretValue','DescribeSecret','CreateSecret'):
        jobs.append(('events-'+action,['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue='+action,
            '--start-time','2026-11-27T04:12:00Z','--end-time','2026-11-27T04:17:00Z'],events))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(diag.read,*job) for job in jobs]
        for f in futures: f.result()
    (out/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()},indent=2))
    print(out)

if __name__=='__main__': main()
