"""Local-only evidence comparison and reviewed permission repair generation."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'test-output/rds-secret-readback-diagnostic-20261127T003725Z'
SIMULATION = ROOT / 'test-output/rds-secret-readback-diagnostic-20261127T005935Z'
REVIEW = ROOT / 'deployment/rds-mysql-alignment/admin-helper'

def load(path): return json.loads(path.read_text(encoding='utf-8-sig'))

def main():
    original = load(REVIEW / 'runtime-policy.REVIEW.json')
    live = load(EVIDENCE / 'role-inline.json')['PolicyDocument']
    endpoint = json.loads(load(EVIDENCE / 'endpoint.json')['VpcEndpoints'][0]['PolicyDocument'])
    expected_endpoint = load(REVIEW / 'endpoint-with-temporary.REVIEW.json')
    repair = load(REVIEW / 'runtime-policy.REVIEW.json')
    statement = next(s for s in repair['Statement'] if s['Sid'] == 'ReadOnlyThisAttemptAppSecrets')
    condition = statement['Condition']['StringEquals']
    condition['aws:ResourceTag/InitializationId'] = condition.pop('secretsmanager:ResourceTag/InitializationId')
    target = REVIEW / 'runtime-policy-recovery.REVIEW.json'
    target.write_text(json.dumps(repair, indent=2) + '\n', encoding='utf-8')
    summary = {'cloudMutations':False, 'secretValueReads':False, 'helperInvocations':0,
        'liveRoleMatchesOriginalReview':live == original,
        'liveEndpointMatchesReview':endpoint == expected_endpoint,
        'confirmedFailedOperation':'secretsmanager:GetSecretValue',
        'failedRequestId':'4ee38417-0b00-4ac6-ac94-0992797a4126',
        'serviceDenialReason':'No identity-based policy allows the action',
        'rootCauseBoundary':'Read permission did not become effective for the existing Prepare Secret; failure occurred before parsing or credential comparison.',
        'unproven':'Why the service-specific tag condition did not match at the historical request; propagation versus service-specific condition behavior is not distinguished.',
        'simulations':{name:load(SIMULATION / (name+'-simulation.json'))['EvaluationResults'][0]['EvalDecision'] for name in ['original','exact-arn','no-condition','global-tag']},
        'proposedRepair':'Replace only the app read tag condition key with aws:ResourceTag/InitializationId; retain region, exact three name patterns, tag value, all other statements.',
        'repairApplied':False, 'recoveryImplemented':False,
        'repairPolicySha256':hashlib.sha256(target.read_bytes()).hexdigest()}
    (EVIDENCE / 'diagnosis-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    for directory in [EVIDENCE,SIMULATION]:
        (directory / 'sha256.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir() if p.is_file() and p.name != 'sha256.json'},indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__ == '__main__': main()
