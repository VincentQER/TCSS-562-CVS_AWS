"""Prepare ONLY the missing-Query DescribeSecret suffix scope repair; no AWS calls."""
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REVIEW=ROOT/'deployment/rds-mysql-alignment/admin-helper'
RESOURCE='arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/query-??????'

def repair():
    before=json.loads((REVIEW/'runtime-policy-exact-existing.REVIEW.json').read_text())
    after=copy.deepcopy(before)
    statement=next(s for s in after['Statement'] if s['Sid']=='DescribeOnlyKnownSecretsAndMissingQuery')
    assert statement['Action']=='secretsmanager:DescribeSecret' and RESOURCE not in statement['Resource']
    statement['Resource'].append(RESOURCE)
    return before,after

def main():
    before,after=repair()
    path=REVIEW/'runtime-policy-exact-query-metadata.REVIEW.json'
    path.write_text(json.dumps(after,indent=2)+'\n')
    print(json.dumps({'status':'REVIEW_ONLY_NOT_APPLIED','onlyChange':'Add bounded Query suffix resource to existing DescribeSecret statement',
        'GetSecretValueChanged':False,'resource':RESOURCE,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},indent=2))

if __name__=='__main__': main()
