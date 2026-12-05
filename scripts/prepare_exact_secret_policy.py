"""Prepare exact-ARN/version review policies locally. Never applies policies or calls AWS."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'deployment/rds-mysql-alignment/admin-helper'
ID='0491946a-c634-4582-beea-20abdbbe6299'
PREFIX='arn:aws:secretsmanager:us-east-2:803964124311:secret:'
PINS={'prepare':(PREFIX+'tcss562-sync/rds-v1/prepare-MiGVgc','ef9ad278-9898-36bb-8b7c-6bf91bf45470'),
      'load':(PREFIX+'tcss562-sync/rds-v1/load-eGrJXH','c7aa777b-d040-38f1-a776-1badf7a5b2c6')}

def policy(query=None):
    current=json.loads((REVIEW/'runtime-policy-recovery.REVIEW.json').read_text())
    result=copy.deepcopy(current)
    result['Statement']=[s for s in result['Statement'] if s['Sid']!='ReadOnlyThisAttemptAppSecrets']
    pins=dict(PINS)
    if query: pins['query']=query
    for role,(arn,version) in pins.items():
        result['Statement'].append({'Sid':'ReadExact'+role.title()+'Version','Effect':'Allow','Action':'secretsmanager:GetSecretValue',
            'Resource':arn,'Condition':{'StringEquals':{'aws:RequestedRegion':'us-east-2','secretsmanager:VersionId':version,'secretsmanager:VersionStage':'AWSCURRENT'}}})
    describe=next(s for s in result['Statement'] if s['Sid']=='DescribeOnlyNewAppNames')
    describe['Sid']='DescribeOnlyKnownSecretsAndMissingQuery'
    describe['Resource']=[arn for arn,version in pins.values()]
    if not query: describe['Resource'].append(PREFIX+'tcss562-sync/rds-v1/query')
    creation=next(s for s in result['Statement'] if s['Sid']=='CreateOnlyThreeTaggedAppSecrets')
    if query: result['Statement'].remove(creation)
    else:
        creation['Sid']='CreateOnlyTaggedQuerySecret'; creation['Resource']=[PREFIX+'tcss562-sync/rds-v1/query-??????']
    return result

def query_token():
    import uuid
    value=bytearray(hashlib.md5((ID+':query').encode()).digest()); value[6]=(value[6]&15)|48; value[8]=(value[8]&63)|128
    return str(uuid.UUID(bytes=bytes(value)))

def events():
    e={'operation':'stageQuerySecret','initializationId':ID,'prepareSecretArn':PINS['prepare'][0],'prepareVersionId':PINS['prepare'][1],
        'loadSecretArn':PINS['load'][0],'loadVersionId':PINS['load'][1],
        'inspectionSha256':'80fd8f4496e9b9c078092b8836f17106b6d0d2db84b2fc1eb571df62a816de7e',
        'acknowledgeExactReadAuthorization':True,'acknowledgeCreateQueryOnly':True}
    return e

def from_receipt(path):
    r=json.loads(path.read_text(encoding='utf-8-sig'))
    if r.get('status')!='QUERY_CREATED_AWAITING_EXACT_AUTHORIZATION' or r.get('initializationId')!=ID or r.get('ddlMayHaveCommitted') is not False:
        raise ValueError('Unaccepted query creation receipt')
    arn=r.get('queryCreatedArn',''); version=r.get('queryCreatedVersionId','')
    if not re.fullmatch(re.escape(PREFIX+'tcss562-sync/rds-v1/query-')+'[A-Za-z0-9]{6}',arn) or version!=query_token():
        raise ValueError('Query identity/version mismatch')
    if r.get('createdSecretArns')!={'query':arn} or r.get('completedStages')!=['SECRET:query'] or r.get('administratorExactAuthorizationRequired') is not True:
        raise ValueError('Unexpected creation scope')
    e=events(); e.pop('acknowledgeCreateQueryOnly'); e.update(operation='inspectExactRecovery',querySecretArn=arn,queryVersionId=version,
        queryCreationReceiptSha256=hashlib.sha256(path.read_bytes()).hexdigest())
    resume=dict(e,operation='resumeExactRecovery',approvedCharset='utf8mb4',approvedCollation='utf8mb4_0900_ai_ci',acknowledgeDdlAutoCommit=True,acknowledgeNoAutomaticRetry=True)
    return policy((arn,version)),e,resume

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--query-receipt',type=Path); p.add_argument('--output-dir',type=Path)
    args=p.parse_args()
    if args.query_receipt:
        if not args.output_dir: p.error('A new output directory is required')
        after,inspect,resume=from_receipt(args.query_receipt); args.output_dir.mkdir(exist_ok=False)
        for name,value in [('runtime-policy-exact-three.REVIEW.json',after),('inspect-exact.REVIEW.event.json',inspect),('resume-exact.REVIEW.event.json',resume)]:
            (args.output_dir/name).write_text(json.dumps(value,indent=2)+'\n')
    else:
        for name,value in [('runtime-policy-exact-existing.REVIEW.json',policy()),('stage-query.REVIEW.event.json',events())]:
            (REVIEW/name).write_text(json.dumps(value,indent=2)+'\n')
        template=policy(('QUERY_ARN_FROM_ACKNOWLEDGED_RECEIPT','QUERY_VERSION_FROM_ACKNOWLEDGED_RECEIPT'))
        (REVIEW/'runtime-policy-exact-three.TEMPLATE.json').write_text(json.dumps(template,indent=2)+'\n')
        print('Local review files only. Query template is NOT an applicable policy.')

if __name__=='__main__': main()
