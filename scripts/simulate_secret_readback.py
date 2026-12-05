"""Offline-policy service simulations only; no resource access or mutation."""
import copy
import json
from diagnose_secret_readback import ROOT, OUT, SECRET, read

def main():
    OUT.mkdir()
    identity = read('identity', ['sts', 'get-caller-identity'])
    assert identity['Arn'] == 'arn:aws:iam::803964124311:user/tcss562-admin'
    original = json.loads((ROOT / 'deployment/rds-mysql-alignment/admin-helper/runtime-policy.REVIEW.json').read_text())
    statement = next(s for s in original['Statement'] if s['Sid'] == 'ReadOnlyThisAttemptAppSecrets')
    context = [{'ContextKeyName': k, 'ContextKeyValues': [v], 'ContextKeyType': 'string'} for k,v in [('aws:RequestedRegion','us-east-2'), ('secretsmanager:ResourceTag/InitializationId','0491946a-c634-4582-beea-20abdbbe6299'), ('aws:ResourceTag/InitializationId','0491946a-c634-4582-beea-20abdbbe6299')]]
    cp = OUT / 'contexts.json'; cp.write_text(json.dumps(context))
    for variant in ('original', 'exact-arn', 'no-condition', 'global-tag'):
        s = copy.deepcopy(statement)
        if variant == 'exact-arn': s['Resource'] = SECRET
        if variant == 'no-condition': s.pop('Condition')
        if variant == 'global-tag':
            conditions = s['Condition']['StringEquals']
            conditions['aws:ResourceTag/InitializationId'] = conditions.pop('secretsmanager:ResourceTag/InitializationId')
        path = OUT / (variant + '-policy.json')
        path.write_text(json.dumps({'Version':'2012-10-17','Statement':[s]}))
        request = OUT / (variant + '-request.json')
        request.write_text(json.dumps({'PolicyInputList':[path.read_text()], 'ActionNames':['secretsmanager:GetSecretValue'], 'ResourceArns':[SECRET], 'ContextEntries':context}))
        read(variant + '-simulation', ['iam','simulate-custom-policy','--cli-input-json','file://' + str(request)])
    print(OUT)

if __name__ == '__main__': main()
