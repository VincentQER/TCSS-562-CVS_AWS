"""Metadata/policy/event audit only. No GetSecretValue or Lambda invocation."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import diagnose_secret_readback as diag

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output'/('helper-effective-permissions-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
ROLE_ARN='arn:aws:iam::803964124311:role/'+diag.ROLE
PREPARE=diag.SECRET
LOAD='arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/load-eGrJXH'

def historical(data):
    rows=[]
    for entry in data.get('Events',[]):
        e=json.loads(entry['CloudTrailEvent']); identity=e.get('userIdentity') or {}
        issuer=identity.get('sessionContext',{}).get('sessionIssuer',{}).get('arn')
        if issuer!=ROLE_ARN: continue
        p=e.get('requestParameters') or {}; message=e.get('errorMessage') or ''
        import re
        row={k:e.get(k) for k in ('eventTime','eventID','requestID','eventName','errorCode','vpcEndpointId','awsRegion')}
        row.update(issuerArn=issuer,sessionArn=identity.get('arn'),secretId=p.get('secretId'),versionId=p.get('versionId'),versionStage=p.get('versionStage'),
            deniedResource=next(iter(re.findall(r'arn:aws:secretsmanager:[a-z0-9-]+:\d{12}:secret:[A-Za-z0-9/!_-]+',message)),None),
            denialCategory='NO_IDENTITY_POLICY_ALLOW' if 'no identity-based policy allows' in message else None)
        rows.append(row)
    return rows

def main():
    OUT.mkdir(); diag.OUT=OUT
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin' or identity.get('Account')!='803964124311': raise SystemExit('Wrong identity')
    role=diag.read('role',['iam','get-role','--role-name',diag.ROLE])
    names=diag.read('inline-names',['iam','list-role-policies','--role-name',diag.ROLE])
    attached=diag.read('attached',['iam','list-attached-role-policies','--role-name',diag.ROLE])
    jobs=[]
    for index,name in enumerate(names.get('PolicyNames',[])):
        jobs.append(('inline-'+str(index),['iam','get-role-policy','--role-name',diag.ROLE,'--policy-name',name],None))
    policies=list(attached.get('AttachedPolicies',[]))
    boundary=role.get('Role',{}).get('PermissionsBoundary',{}).get('PermissionsBoundaryArn')
    if boundary: policies.append({'PolicyArn':boundary})
    for index,p in enumerate(policies):
        meta=diag.read('managed-'+str(index),['iam','get-policy','--policy-arn',p['PolicyArn']])
        jobs.append(('managed-version-'+str(index),['iam','get-policy-version','--policy-arn',p['PolicyArn'],'--version-id',meta['Policy']['DefaultVersionId']],None))
    for label,arn in [('prepare',PREPARE),('load',LOAD)]:
        jobs.extend([(label+'-metadata',['secretsmanager','describe-secret','--secret-id',arn],None),
            (label+'-resource-policy',['secretsmanager','get-resource-policy','--secret-id',arn],None)])
        context=[{'ContextKeyName':k,'ContextKeyValues':[v],'ContextKeyType':'string'} for k,v in [('aws:RequestedRegion','us-east-2'),('aws:ResourceTag/InitializationId','0491946a-c634-4582-beea-20abdbbe6299'),('lambda:SourceFunctionArn','arn:aws:lambda:us-east-2:803964124311:function:tcss562-sync-rds-admin-once'),('secretsmanager:VersionStage','AWSCURRENT')]]
        path=OUT/(label+'-simulation-input.json')
        path.write_text(json.dumps({'PolicySourceArn':ROLE_ARN,'ActionNames':['secretsmanager:GetSecretValue'],'ResourceArns':[arn],'ContextEntries':context}))
        jobs.append((label+'-simulation',['iam','simulate-principal-policy','--cli-input-json','file://'+str(path)],None))
    jobs.extend([('endpoint',['ec2','describe-vpc-endpoints','--vpc-endpoint-ids','vpce-0af3bbbb027193da6'],None),
        ('kms-key',['kms','describe-key','--key-id','alias/aws/secretsmanager'],None),
        ('kms-policy',['kms','get-key-policy','--key-id','alias/aws/secretsmanager','--policy-name','default'],None),
        ('get-events',['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue=GetSecretValue','--start-time','2026-11-27T02:57:00Z','--end-time','2026-11-27T03:01:00Z'],historical)])
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(diag.read,*job) for job in jobs]
        for f in futures: f.result()
    (OUT/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()},indent=2))
    print(OUT)

if __name__=='__main__': main()
