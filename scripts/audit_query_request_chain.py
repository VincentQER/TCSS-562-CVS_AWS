"""Complete read-only request-chain audit; never retrieves Secret values or invokes Lambda."""
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import re
import diagnose_secret_readback as diag

ROOT=Path(__file__).resolve().parents[1]
EXECUTION=ROOT/'test-output/rds-metadata-continuation-20261127-01'
ROLE_ARN='arn:aws:iam::803964124311:role/'+diag.ROLE
ROLE_IDS={'prepare':'b99ffb5a-c6fa-45ac-bc37-9861ea3eac0d','load':'f2a423aa-87fc-420a-a012-2ada2c38ec9e','query':'5c14712b-3574-4a65-8cd4-2ed3538baf59'}
OUT=ROOT/'test-output'/('query-request-chain-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))

def events(data):
    rows=[]
    for entry in data.get('Events',[]):
        e=json.loads(entry['CloudTrailEvent']); identity=e.get('userIdentity') or {}
        session=identity.get('sessionContext') or {}; issuer=session.get('sessionIssuer') or {}
        if issuer.get('arn')!=ROLE_ARN: continue
        params=e.get('requestParameters'); error=e.get('errorMessage') or ''
        row={k:e.get(k) for k in ('eventTime','eventName','eventSource','eventID','requestID','awsRegion','recipientAccountId','errorCode','vpcEndpointId','readOnly')}
        row['caller']={k:identity.get(k) for k in ('type','arn','principalId','accountId','invokedBy')}
        row['sessionIssuer']={k:issuer.get(k) for k in ('type','arn','principalId','accountId','userName')}
        row['sessionCreationDate']=(session.get('attributes') or {}).get('creationDate')
        row['requestParametersState']='ABSENT' if 'requestParameters' not in e else ('NULL' if params is None else ('OBJECT' if isinstance(params,dict) else 'OTHER'))
        row['requestFields']={k:(params.get(k) if isinstance(params,dict) else None) for k in ('secretId','versionId','versionStage')}
        row['requestFieldPresence']={k:(k in params if isinstance(params,dict) else None) for k in ('secretId','versionId','versionStage')}
        row['resourceArns']=[r.get('ARN') for r in (e.get('resources') or []) if isinstance(r,dict) and r.get('ARN','').startswith('arn:aws:secretsmanager:')]
        row['deniedResourceToken']=next(iter(re.findall(r'on resource: ([A-Za-z0-9:/!_?*.-]+)',error)),None)
        row['denialReason']='NO_IDENTITY_POLICY_ALLOW' if 'no identity-based policy allows' in error else ('EXPLICIT_DENY' if 'explicit deny' in error.lower() else None)
        # Only retain canonical IAM errors, never arbitrary service payloads or auth debug.
        canonical=re.fullmatch(r'User: arn:aws:sts::803964124311:assumed-role/[A-Za-z0-9_/-]+ is not authorized to perform: secretsmanager:GetSecretValue on resource: arn:aws:secretsmanager:us-east-2:803964124311:secret:[A-Za-z0-9/!_-]+ because no identity-based policy allows the secretsmanager:GetSecretValue action',error)
        row['canonicalErrorMessage']=error if canonical else None
        row['errorMessageSha256']=hashlib.sha256(error.encode()).hexdigest() if error else None
        sdk=re.search(r'aws-sdk-java/[A-Za-z0-9.]+',e.get('userAgent') or '')
        row['sdkUserAgentVersion']=sdk.group(0) if sdk else None
        tls=e.get('tlsDetails') or {}
        row['tls']={k:tls.get(k) for k in ('tlsVersion','cipherSuite','clientProvidedHostHeader')}
        row['additionalEventDataKeys']=sorted((e.get('additionalEventData') or {}).keys())
        rows.append(row)
    return rows

def main():
    OUT.mkdir(); diag.OUT=OUT
    identity=diag.read('collector-identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin' or identity.get('Account')!='803964124311': raise SystemExit('Wrong identity')
    role=diag.read('helper-role',['iam','get-role','--role-name',diag.ROLE])['Role']
    names=diag.read('inline-names',['iam','list-role-policies','--role-name',diag.ROLE])
    attached=diag.read('attached',['iam','list-attached-role-policies','--role-name',diag.ROLE])
    pins=json.loads((EXECUTION/'inspectExactRecovery-response.json').read_text())
    jobs=[]
    for i,name in enumerate(names.get('PolicyNames',[])):
        jobs.append(('inline-'+str(i),['iam','get-role-policy','--role-name',diag.ROLE,'--policy-name',name],None))
    managed=[p['PolicyArn'] for p in attached.get('AttachedPolicies',[])]
    boundary=role.get('PermissionsBoundary',{}).get('PermissionsBoundaryArn')
    if boundary: managed.append(boundary)
    for i,arn in enumerate(managed):
        policy=diag.read('managed-'+str(i),['iam','get-policy','--policy-arn',arn])
        jobs.append(('managed-version-'+str(i),['iam','get-policy-version','--policy-arn',arn,'--version-id',policy['Policy']['DefaultVersionId']],None))
    for role_name,arn in pins['applicationSecretArns'].items():
        jobs.extend([(role_name+'-metadata',['secretsmanager','describe-secret','--secret-id',arn],None),
            (role_name+'-resource-policy',['secretsmanager','get-resource-policy','--secret-id',arn],None)])
    jobs.extend([('endpoint',['ec2','describe-vpc-endpoints','--vpc-endpoint-ids','vpce-0af3bbbb027193da6'],None),
        ('helper-state',['lambda','get-function-configuration','--function-name','tcss562-sync-rds-admin-once','--query',
            '{FunctionArn:FunctionArn,Role:Role,Handler:Handler,Runtime:Runtime,Architectures:Architectures,CodeSha256:CodeSha256,RevisionId:RevisionId,State:State,LastUpdateStatus:LastUpdateStatus,VpcConfig:VpcConfig}'],None),
        ('kms-key',['kms','describe-key','--key-id','alias/aws/secretsmanager'],None),
        ('get-history',['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue=GetSecretValue',
            '--start-time','2026-11-27T04:12:00Z','--end-time','2026-11-27T04:17:00Z'],events)])
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(diag.read,*job) for job in jobs]
        for f in futures: f.result()
    key=json.loads((OUT/'kms-key.json').read_text())['KeyMetadata']['Arn']
    diag.read('kms-policy',['kms','get-key-policy','--key-id',key,'--policy-name','default'])
    rows=json.loads((OUT/'get-history.json').read_text())
    selected={role_name:next((e for e in rows if e['requestID']==request_id),None) for role_name,request_id in ROLE_IDS.items()}
    (OUT/'same-inspection-request-comparison.json').write_text(json.dumps(selected,indent=2)+'\n')
    (OUT/'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()},indent=2)+'\n')
    print(OUT)

if __name__=='__main__': main()
