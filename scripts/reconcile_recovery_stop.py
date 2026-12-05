"""Read-only reconciliation after recovery STOP; never invokes or retrieves values."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import diagnose_secret_readback as diag

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output'/('rds-load-secret-reconciliation-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
PREPARE=diag.SECRET
LOAD='arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/load-eGrJXH'

def main():
    OUT.mkdir(); diag.OUT=OUT
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin' or identity.get('Account')!='803964124311': raise SystemExit('Wrong identity')
    jobs=[('prepare-metadata',['secretsmanager','describe-secret','--secret-id',PREPARE],None),
        ('load-metadata',['secretsmanager','describe-secret','--secret-id',LOAD],None),
        ('load-versions',['secretsmanager','list-secret-version-ids','--secret-id',LOAD,'--include-deprecated'],None),
        ('query-absence',['secretsmanager','describe-secret','--secret-id','tcss562-sync/rds-v1/query'],None),
        ('helper-policy',['iam','get-role-policy','--role-name',diag.ROLE,'--policy-name','RdsAdminOnceRuntime'],None),
        ('endpoint',['ec2','describe-vpc-endpoints','--vpc-endpoint-ids','vpce-0af3bbbb027193da6'],None),
        ('helper-state',['lambda','get-function-configuration','--function-name','tcss562-sync-rds-admin-once','--query','{CodeSha256:CodeSha256,RevisionId:RevisionId,State:State,LastUpdateStatus:LastUpdateStatus,Role:Role,Handler:Handler}'],None),
        ('rds-state',['rds','describe-db-instances','--db-instance-identifier','tcss562-sync-rds-mysql','--query','DBInstances[0].{Status:DBInstanceStatus,Engine:Engine,Version:EngineVersion,Class:DBInstanceClass,GiB:AllocatedStorage,Storage:StorageType,Iops:Iops,Throughput:StorageThroughput,MultiAZ:MultiAZ,Public:PubliclyAccessible,Endpoint:Endpoint,Pending:PendingModifiedValues}'],None)]
    for operation in ('CreateSecret','DescribeSecret','GetSecretValue'):
        jobs.append(('events-'+operation,['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue='+operation,'--start-time','2026-11-27T02:57:00Z','--end-time','2026-11-27T03:01:00Z'],diag.events))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=[pool.submit(diag.read,*job) for job in jobs]
        for future in results: future.result()
    (OUT/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()},indent=2))
    print(OUT)

if __name__=='__main__': main()
