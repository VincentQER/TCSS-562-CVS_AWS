"""Validate/simulate the local review policy through read-only IAM APIs only."""
import datetime
import json
from pathlib import Path
import diagnose_secret_readback as diag
import prepare_exact_secret_policy as exact

ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'test-output'/('exact-policy-validation-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    out.mkdir(); diag.OUT=out
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin': raise SystemExit('Wrong identity')
    policy=exact.policy(); path=exact.REVIEW/'runtime-policy-exact-existing.REVIEW.json'
    validated=diag.read('validate',['accessanalyzer','validate-policy','--policy-document','file://'+str(path),'--policy-type','IDENTITY_POLICY'])
    if any(f.get('findingType')=='ERROR' for f in validated.get('findings',[])): raise SystemExit('Policy validation errors')
    tests=[('prepare-correct',exact.PINS['prepare'][0],exact.PINS['prepare'][1],'allowed'),
        ('load-correct',exact.PINS['load'][0],exact.PINS['load'][1],'allowed'),
        ('load-wrong-version',exact.PINS['load'][0],'00000000-0000-0000-0000-000000000000','implicitDeny'),
        ('load-without-version',exact.PINS['load'][0],None,'implicitDeny'),
        ('query-before-grant',exact.PREFIX+'tcss562-sync/rds-v1/query-QRY123',exact.query_token(),'implicitDeny'),
        ('unrelated-secret',exact.PREFIX+'unrelated-ABC123',exact.PINS['load'][1],'implicitDeny')]
    for name,arn,version,expected in tests:
        context=[{'ContextKeyName':k,'ContextKeyValues':[v],'ContextKeyType':'string'} for k,v in [('aws:RequestedRegion','us-east-2'),('secretsmanager:VersionStage','AWSCURRENT')]]
        if version: context.append({'ContextKeyName':'secretsmanager:VersionId','ContextKeyValues':[version],'ContextKeyType':'string'})
        request={'PolicyInputList':[json.dumps(policy)],'ActionNames':['secretsmanager:GetSecretValue'],'ResourceArns':[arn],'ContextEntries':context}
        p=out/(name+'-input.json'); p.write_text(json.dumps(request))
        result=diag.read(name,['iam','simulate-custom-policy','--cli-input-json','file://'+str(p)])
        if result['EvaluationResults'][0]['EvalDecision']!=expected: raise SystemExit('Unexpected simulation: '+name)
    print(out)

if __name__=='__main__': main()
