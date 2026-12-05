"""Local evidence summary and documentation after Query exact-read failure; no AWS calls."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-metadata-continuation-20261127-01'
RECON=ROOT/'test-output/query-exact-read-reconciliation-20261127T041610Z'
HISTORY=ROOT/'test-output/query-denial-history-20261127T041938Z'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    created=load(OUT/'stageQuerySecret-response.json'); failed=load(OUT/'inspectExactRecovery-response.json')
    current=load(RECON/'policy-current.json')['PolicyDocument']; expected=load(OUT/'exact-three-policy.json')
    assert current==expected
    assert all('secretsmanager:CreateSecret' not in (s['Action'] if isinstance(s['Action'],list) else [s['Action']]) for s in current['Statement'])
    assert all('secretsmanager:TagResource' not in (s['Action'] if isinstance(s['Action'],list) else [s['Action']]) for s in current['Statement'])
    event=next(e for e in load(HISTORY/'get-events.json') if e['requestID']==failed['secretServiceRequestId'])
    assert event['eventName']=='GetSecretValue' and event['denialCategory']=='NO_IDENTITY_POLICY_ALLOW'
    assert event['deniedResourceToken']==created['queryCreatedArn']
    summary={'status':'STOPPED_QUERY_EXACT_READ_NO_RETRY','identitiesAndTargetVerified':True,
        'priorStageWriteAbsenceConfirmed':True,'priorQueryAbsenceExplicitResourceNotFound':True,
        'metadataRepairAppliedAndReadBack':True,'helperReuploaded':False,'additionalStageQuerySecretInvocations':1,
        'stageQuerySecretStatus':created['status'],'queryCreatedOnce':True,'queryArn':created['queryCreatedArn'],'queryVersionId':created['queryCreatedVersionId'],
        'queryMetadataOwnershipAndSoleCurrentVersionVerified':True,'threeExactReadPolicyAppliedAndReadBack':True,
        'helperCreateSecretAndTagResourcePermissionsRemoved':True,'queryAuthorizationPolicySha256':sha(OUT/'exact-three-policy.json'),
        'policyCurrentSemanticallyMatchesReviewedReceiptGeneratedPolicy':current==expected,
        'prepareAndLoadPinnedValueReads':'SUCCEEDED_IN_HELPER_MEMORY_NO_VALUES_OUTPUT',
        'inspectExactRecoveryInvocations':1,'inspectStatus':failed['status'],'failedStage':failed['stage'],
        'failedOperation':event['eventName'],'failedRequestId':event['requestID'],'failedEventId':event['eventID'],
        'serviceReason':'No identity-based policy allows the Query GetSecretValue action',
        'preciseHistoricalAuthorizationMismatchMechanism':'UNRESOLVED; no propagation, password or KMS cause asserted',
        'noFurtherPolicyBroadeningProposed':True,'resumeExactRecoveryInvocations':0,'ddlReached':False,
        'businessFunctionDeployments':0,'businessRoleOrEndpointChanges':False,'prepareInvocations':0,'dataRounds':0,'timingSamples':0,
        'allThreeSecretsRetainedUnmodifiedAfterCreation':True,'cleanup':'NOT_RUN_RESOURCES_PRESERVED',
        'automaticRetry':False,'automaticRollback':False,'requestsInFlight':False,'localRoundLockPresent':(ROOT/'.local-round.lock').exists(),
        'helperFinalState':load(RECON/'helper-state.json'),'rdsFinalState':load(RECON/'rds-state.json'),
        'oldStopsReportsPackagesAndAuroraPreserved':True,'queryCreationMustNotBeReplayed':True}
    (OUT/'execution-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    text='''## Query created and exact authorization complete; read-only Query verification STOPPED - 2026-11-27 UTC

User explicitly authorized the single DescribeSecret repair, a fresh absence check and one additional stageQuerySecret call, then the previously approved downstream flow. Verified both identities/account803964124311/Ohio, last handler writesMayHaveCommitted=false/ddl=false/no attempted Secrets, explicit current Query ResourceNotFound, original helper owner/hash/RevisionId and RDS target. Applied ONLY metadata suffix repair and readback matched. Reused existing Active helper; no code re-upload. ONE additional stageQuerySecret SUCCEEDED. Prepare/Load pinned credentials were read successfully inside helper memory, never output. Created Query ONCE, returned QUERY_CREATED_AWAITING_EXACT_AUTHORIZATION; no Query read or DDL in that stage.

Actual Query ARN arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/query-MpoX5t; version f7af9bdd-c283-319b-9cd2-14c914e040a6. Administrator metadata/version-list/owner/key checks passed. Generated phase-B policy from actual acknowledged response SHA2565fc5133edbcde6de12aee0716b61ff7af9c097813772c5de14e4b5e061f2182d; applied/read back three exact ARN/version/AWSCURRENT/Ohio read grants, removed ALL helper CreateSecret/TagResource rights. Correct pin simulations allowed; wrong/unrelated denied. No wildcard GetSecretValue grant, endpoint/KMS/business role or existing Secret change.

ONE inspectExactRecovery then STOPPED at EXACT_READ_PINNED_QUERY: AccessDeniedException request5c14712b-3574-4a65-8cd4-2ed3538baf59. CloudTrail event06536efa-d8ce-3ca9-980a-f455d1932d92 at04:15:07Z confirms GetSecretValue denied on exact Query ARN; AWS reason no identity-based policy allows the action. Prepare and Load pinned reads succeeded in that same inspection. Rejected event requestParameters are null; expected version/stage come from frozen event/source and metadata, not that denied event. Full actual inspection snapshot matched the approved fingerprint, TLSv1.3 VERIFY_IDENTITY and no target schema/accounts. No resumeExactRecovery was invoked; no DDL reached.

Stopped ALL writes and did only metadata/policy/role/endpoint/state/history reconciliation. All three Secrets exist with expected owners and sole pinned AWSCURRENT versions; Query has no resource policy. Current helper policy exactly equals generated phase B, no attached policies/boundary, no creation/tagging rights. Endpoint unchanged. RDS remains available with target configuration; helper remains Active/Successful at unchanged RevisionId0ed3476c-d39c-4913-9dda-5431717c68ae. The exact reason for historical authorization mismatch remains UNRESOLVED. Policy update request began04:14:58Z and inspection request04:15:05Z, but timing alone does not prove propagation. AWS documents IAM eventual consistency/cache effects and simulator/live differences; neither is evidence that this specific failure was propagation. Do not keep broadening or rewriting permissions, infer password mismatch, or equate simulation/readback with live acceptance.

NO business bindings/deployment, Prepare,1K, timing samples or cleanup. All old Aurora/permissions/packages/STOPs/reports, temporary helper/role/log/endpoint statements and the three application Secrets retained. No automatic retry, rollback, deletion, rotation, duplicate Query or lock removal; no request remains in flight. Do not rerun stageQuerySecret or the previous continuation controllers, which correctly expect Query absence. Any user-directed continuation must freeze the accepted three exact grants, preserve actual Query receipt/pins, recheck all metadata/current state, and explicitly authorize a new single READ-ONLY inspectExactRecovery acceptance check before first resumeExactRecovery/DDL. No new IAM privilege is proposed. Persistent denial should be investigated with exact request evidence, not data tests or broader permissions.

Execution test-output/rds-metadata-continuation-20261127-01 contains safe call intents/receipts, real creation checkpoint, phase-B policy/simulations, failed inspection and STOP. Reconciliation test-output/query-exact-read-reconciliation-20261127T041610Z; filtered exact failure history test-output/query-denial-history-20261127T041938Z. Initial empty history was not treated as no request; a later history-only read found the event without repeating the value read. Source docs https://docs.aws.amazon.com/IAM/latest/UserGuide/troubleshoot.html#troubleshoot_general_eventual-consistency and https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html . Joe current startTime clarification remains recorded and is not a blocker; no SAAF/table/large test added.

'''
    for relative in ['deployment/HANDOFF.md','deployment/PROGRESS.md','deployment/rds-mysql-alignment/IMPLEMENTATION.md','deployment/rds-mysql-alignment/admin-helper/secret-recovery.REVIEW.md']:
        p=ROOT/relative; old=p.read_text(encoding='utf-8-sig'); header,body=old.split('\n',1)
        p.write_text(header+'\n\n'+text+body.lstrip('\n'),encoding='utf-8')
    for folder in [OUT,RECON,HISTORY]:
        (folder/'evidence-sha256.json').write_text(json.dumps({p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file() and p.name!='evidence-sha256.json'},indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
