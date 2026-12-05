"""Final read-only release/state/session evidence. No invocation, values, SQL or mutation."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import diagnose_secret_readback as diag

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-helper-refresh-execution-20261127-01/final-readonly'
ROLE_NAMES=['tcss562-sync-rds-admin-once-role','tcss562-sync-prepare-round-role','tcss562-sync-load-exec','tcss562-sync-query-exec']

def events(data):
    rows=[]
    for entry in data.get('Events',[]):
        e=json.loads(entry['CloudTrailEvent']); identity=e.get('userIdentity') or {}
        issuer=(identity.get('sessionContext') or {}).get('sessionIssuer') or {}
        if issuer.get('userName') not in ROLE_NAMES: continue
        p=e.get('requestParameters') or {}
        rows.append({'time':e.get('eventTime'),'requestId':e.get('requestID'),'eventId':e.get('eventID'),'region':e.get('awsRegion'),
            'callerArn':identity.get('arn'),'issuerArn':issuer.get('arn'),'roleName':issuer.get('userName'),
            'sessionCreationDate':((identity.get('sessionContext') or {}).get('attributes') or {}).get('creationDate'),
            'secretId':p.get('secretId'),'versionId':p.get('versionId'),'versionStage':p.get('versionStage'),
            'errorCode':e.get('errorCode'),'vpcEndpointId':e.get('vpcEndpointId')})
    return rows

def main():
    OUT.mkdir(exist_ok=False); diag.OUT=OUT
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin' or identity.get('Account')!='803964124311': raise SystemExit('Wrong identity')
    execution=OUT.parent; pins=json.loads((execution/'resumeExactRecovery-response.json').read_text())
    jobs=[('helper-function-absence',['lambda','get-function-configuration','--function-name','tcss562-sync-rds-admin-once','--query','{Arn:FunctionArn,Code:CodeSha256,State:State}'],None),
        ('helper-role-absence',['iam','get-role','--role-name','tcss562-sync-rds-admin-once-role'],None),
        ('endpoint',['ec2','describe-vpc-endpoints','--vpc-endpoint-ids','vpce-0af3bbbb027193da6','--query','VpcEndpoints[0].{State:State,Policy:PolicyDocument}'],None),
        ('retained-helper-log-group',['logs','describe-log-groups','--log-group-name-prefix','/aws/lambda/tcss562-sync-rds-admin-once','--query',"logGroups[?logGroupName=='/aws/lambda/tcss562-sync-rds-admin-once'].{Name:logGroupName,Retention:retentionInDays,StoredBytes:storedBytes}"],None),
        ('old-aurora-preserved',['rds','describe-db-clusters','--db-cluster-identifier','tcss562-sync-aurora','--query','DBClusters[0].{Identifier:DBClusterIdentifier,Status:Status,Engine:Engine,Version:EngineVersion}'],None),
        ('new-rds-final',['rds','describe-db-instances','--db-instance-identifier','tcss562-sync-rds-mysql','--query',
            'DBInstances[0].{Status:DBInstanceStatus,Engine:Engine,Version:EngineVersion,Class:DBInstanceClass,GiB:AllocatedStorage,Storage:StorageType,Iops:Iops,Throughput:StorageThroughput,MultiAZ:MultiAZ,Public:PubliclyAccessible,Pending:PendingModifiedValues}'],None),
        ('successful-secret-request-history',['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue=GetSecretValue',
            '--start-time','2026-11-27T04:55:00Z','--end-time','2026-11-27T05:02:00Z'],events)]
    for role,arn in pins['applicationSecretArns'].items():
        jobs.append((role+'-secret-preserved',['secretsmanager','describe-secret','--secret-id',arn],None))
    for suffix in ('transform','prepare-round','load','query'):
        jobs.append(('function-final-'+suffix,['lambda','get-function-configuration','--function-name','tcss562-sync-'+suffix,'--query',
            '{Name:FunctionName,Code:CodeSha256,Revision:RevisionId,State:State,Update:LastUpdateStatus,Memory:MemorySize,Runtime:Runtime,Role:Role}'],None))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(diag.read,*job) for job in jobs]
        for f in futures: f.result()
    # An absence result requires its explicit service exception, never a generic failure.
    assert '(ResourceNotFoundException)' in (OUT/'helper-function-absence.stderr.txt').read_text()
    assert '(NoSuchEntity)' in (OUT/'helper-role-absence.stderr.txt').read_text()
    ep=json.loads((OUT/'endpoint.json').read_text())
    assert ep['State']=='available' and json.loads(ep['Policy'])==json.loads((execution/'endpoint-final.json').read_text())
    for role,arn in pins['applicationSecretArns'].items():
        meta=json.loads((OUT/(role+'-secret-preserved.json')).read_text())
        assert meta['ARN']==arn and meta['VersionIdsToStages']=={pins['pinnedSecretVersions'][role]:['AWSCURRENT']} and not meta.get('DeletedDate')
    for suffix in ('transform','prepare-round','load','query'):
        state=json.loads((OUT/('function-final-'+suffix+'.json')).read_text())
        assert state['State']=='Active' and state['Update']=='Successful' and state['Code']=='lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo='
    (OUT/'evidence-sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()},indent=2)+'\n')
    print(OUT)

if __name__=='__main__': main()
