"""Read-only helper update metadata, local bytecode and an unapplied single-refresh review."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import diagnose_secret_readback as diag

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/query-request-chain-20261127T043850Z'
PACKAGE=ROOT/'test-output/rds-admin-helper-exact-staged-20261127/package'
REVIEW=ROOT/'deployment/rds-mysql-alignment/admin-helper'

def main():
    diag.OUT=OUT
    identity=diag.read('completion-identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin': raise SystemExit('Wrong identity')
    query='{LastModified:LastModified,RevisionId:RevisionId,CodeSha256:CodeSha256,State:State,LastUpdateStatus:LastUpdateStatus,Description:Description,Role:Role,Handler:Handler,MemorySize:MemorySize,Timeout:Timeout,VpcConfig:VpcConfig,Runtime:Runtime,Architectures:Architectures}'
    state=diag.read('helper-update-metadata',['lambda','get-function-configuration','--function-name','tcss562-sync-rds-admin-once','--query',query])
    code=base64.b64encode(hashlib.sha256((PACKAGE/'lambda-rds-admin-exact-staged.zip').read_bytes()).digest()).decode()
    if state['CodeSha256']!=code: raise SystemExit('Deployed artifact mismatch')
    result=subprocess.run(['javap','-p','-c','-classpath',str(PACKAGE/'rds-admin-exact-staged.jar'),'edu.uw.tcss562.tlq.RdsAdminOnceHandler$AwsStore'],capture_output=True,text=True)
    (OUT/'deployed-artifact-AwsStore-bytecode.txt').write_text(result.stdout)
    (OUT/'bytecode.stderr.txt').write_text(result.stderr)
    if result.returncode: raise SystemExit('Bytecode inspection failed')
    required=['GetSecretValueRequest$Builder.secretId','GetSecretValueRequest$Builder.versionId','GetSecretValueRequest$Builder.versionStage','AWSCURRENT','Region.US_EAST_2']
    checks={key:key in result.stdout for key in required}
    if not all(checks.values()): raise SystemExit('Bytecode request construction missing expected fields')
    (OUT/'artifact-request-construction.json').write_text(json.dumps({'cloudZipHashMatchesLocal':True,'codeSha256':code,
        'jarSha256':hashlib.sha256((PACKAGE/'rds-admin-exact-staged.jar').read_bytes()).hexdigest(),'bytecodeChecks':checks,
        'historicalQueryWireFieldsProven':False},indent=2)+'\n')
    request={'FunctionName':'tcss562-sync-rds-admin-once','RevisionId':state['RevisionId'],
        'Description':'RDS exact Secret policy checkpoint 94057f0b70d39872; initialization 0491946a-c634-4582-beea-20abdbbe6299'}
    plan={'status':'REVIEW_ONLY_NOT_APPLIED','account':'803964124311','profile':'tcss562-admin','region':'us-east-2',
        'singleCloudMutation':'lambda:UpdateFunctionConfiguration (Description only)', 'request':request,
        'beforeImage':state,'requiredBeforeApply':['Exact identity and current RevisionId/config/hash match','All three Secret pins/owners match','Current phase-B role and endpoint unchanged','No active helper invocation/unresolved round lock'],
        'preserve':['IAM policies','execution role','Secret values/versions/tags','handler/runtime/memory/timeout/VPC/environment/code','business functions','all old resources/reports'],
        'afterApply':['Read-only Active/Successful and new RevisionId acceptance','Verify code/role/all operational configuration unchanged',
            'Only after explicit authorization: ONE inspectExactRecovery using the existing three pins, no DDL',
            'Correlate new CloudTrail sessionCreationDate, actual version fields and all three successful requests',
            'Only after acceptance: first resumeExactRecovery then reviewed deployment/single1K/scoped cleanup'],
        'stopOn':['Any error or uncertain submission','Unexpected drift','New inspection failure'],
        'automaticRetry':False,'automaticRollback':False,'additionalIamGrantProposed':False,
        'diagnosticLimitation':'Credential creation before the grant plus absent helper refresh is a documented workflow gap, not proof of every internal historical authorization decision.',
        'officialBasis':'https://docs.aws.amazon.com/lambda/latest/dg/permissions-executionrole-update.html'}
    (REVIEW/'helper-execution-refresh.REVIEW.json').write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps({'helperLastModified':state['LastModified'],'revision':state['RevisionId'],'descriptionBefore':state.get('Description'),
        'bytecodeChecks':checks,'refreshReviewOnly':True},indent=2))

if __name__=='__main__': main()
