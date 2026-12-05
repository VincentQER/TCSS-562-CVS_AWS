"""Local-only STOP evidence and project checkpoint update; no AWS calls."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-exact-execution-20261127-01'
RECON=ROOT/'test-output/exact-stage-stop-reconciliation-20261127T040715Z'
HISTORY=ROOT/'test-output/exact-metadata-scope-20261127T040815Z'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    response=load(OUT/'stageQuerySecret-response.json')
    request=response['secretServiceRequestId']
    event=next(e for e in load(HISTORY/'describe-history.json') if e['requestID']==request)
    assert event['eventName']=='DescribeSecret' and event['deniedResourceToken']=='tcss562-sync/rds-v1/query'
    assert response['writesMayHaveCommitted'] is False and response['ddlMayHaveCommitted'] is False
    before=load(ROOT/'deployment/rds-mysql-alignment/admin-helper/runtime-policy-exact-existing.REVIEW.json')
    assert load(RECON/'policy-current.json')['PolicyDocument']==before
    summary={'status':'STOPPED_METADATA_AUTHORIZATION_NO_RETRY','identitiesAndTargetVerified':True,'exactExistingPolicyAppliedAndReadBack':True,
        'helperUpdatedAndVerified':True,'helperFinalState':load(RECON/'helper-state.json'),'stageQuerySecretInvocations':1,
        'queryCreated':False,'queryAbsence':'EXPLICIT_ADMIN_RESOURCE_NOT_FOUND','failedAction':'secretsmanager:DescribeSecret',
        'failedResourceToken':event['deniedResourceToken'],'failedRequestId':request,'failedEventId':event['eventID'],
        'serviceReason':'No identity-based policy allows this metadata action',
        'rootCause':'Phase-A metadata narrowing did not cover the absent Query name check; Prepare/Load DescribeSecret succeeded.',
        'applicationPinnedValueReadsReached':False,'queryValueRead':False,'cliSecretValueReads':False,'sqlDdlReached':False,
        'businessRoleOrEndpointChanges':False,'businessDeployments':0,'prepareInvocations':0,'dataRounds':0,'timingSamples':0,
        'cleanup':'NOT_RUN_PRESERVE_ALL_RESOURCES','automaticRetry':False,'automaticRollback':False,'requestsInFlight':False,
        'rdsFinalState':load(RECON/'rds-state.json'),'localRoundLockPresent':(ROOT/'.local-round.lock').exists(),
        'metadataRepairPolicy':'deployment/rds-mysql-alignment/admin-helper/runtime-policy-exact-query-metadata.REVIEW.json',
        'metadataRepairSha256':'e90f28f38047d3191af4fb4b9ff7d256140159f9cdd26406463c4fde98138159',
        'metadataRepairApplied':False,'additionalStageInvocationAuthorizedAfterStop':False,
        'continuationScriptPreparedNotRun':'scripts/continue_exact_metadata_recovery.py',
        'joeCurrentStartTime':'Teammate reports current implementation uses startTime; old initializationTime finding applies only to pinned source, not current deployment.',
        'saafBlocksThisFlow':False}
    (OUT/'execution-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    text='''## Exact authorization/helper update accepted; absent-Query metadata check STOPPED - 2026-11-27 UTC

Admin/dev identities, target RDS available/configuration, helper ownership/RevisionId and approved ZIP/JAR hashes passed. Exact phase-A helper policy applied/read back and correct-pin simulations passed. One existing-helper code update accepted; Active/Successful/config verified, Base64 sHkUSACQbU1TLjsAM25UPitomiyg+MVP31+pYrcICZU=, RevisionId0ed3476c-d39c-4913-9dda-5431717c68ae. No endpoint/business-role change.

ONE stageQuerySecret stopped at EXACT_INSPECT_GUARDS BEFORE any Secret creation/application pinned-value read/DDL. SDK AccessDeniedException requestf67d2dea-05c3-4cda-aafa-dce6329a551e is corroborated by historical event25570a5d-2667-3436-b4b2-c146215df7e3: DescribeSecret denied on missing name tcss562-sync/rds-v1/query, reason no identity-based policy allows it. Prepare/Load DescribeSecret succeeded. Administrator Query read explicitly ResourceNotFoundException; existing two Secrets unchanged. The prepared phase-A metadata narrowing was incomplete for this absent-name guard. This is not another observed GetSecretValue failure, password mismatch, propagation conclusion or SAAF blocker. Initial empty history response was not treated as absence; later history identified the exact request. Multi-resource IAM simulation must be read via its individual ResourceSpecificResults, not its aggregate decision alone.

All writes stopped. No Query created, schema/account/table/grant DDL, business binding/deployment, Prepare,1K or cleanup; timing samples0. Master was read only inside authorized helper memory for the read-only JDBC inspection, never returned/logged. New helper and phase-A policy remain, all previous resources/Secrets/logs/packages/STOPs/reports retained; no automatic retry, rollback or lock removal. No request remains running. RDS remains available. Evidence test-output/rds-exact-execution-20261127-01/execution-summary.json, test-output/exact-stage-stop-reconciliation-20261127T040715Z and test-output/exact-metadata-scope-20261127T040815Z.

Unapplied metadata-only repair runtime-policy-exact-query-metadata.REVIEW.json SHA256e90f28f38047d3191af4fb4b9ff7d256140159f9cdd26406463c4fde98138159 adds ONLY query-?????? to the DescribeSecret metadata statement, retaining Ohio. Exact GetSecretValue ARNs/versions/AWSCURRENT, creation scope and all other statements unchanged; local delta test passes. This bounded metadata pattern is not a wildcard Secret-value grant. No new helper package/upload needed. Detailed review remains in admin-helper/secret-recovery.REVIEW.md. New scripts/continue_exact_metadata_recovery.py is prepared/compiled but NOT RUN: fresh evidence/current-state checks, one metadata repair, reuse deployed helper, then ONE ADDITIONAL stageQuerySecret invocation followed by the previously approved exact-Query/inspect/resume/deployment/one1K/cleanup gates. It never bypasses or deletes prior STOP. Applying this new permission and the additional stage invocation require explicit user continuation after the actual failure; no silent retry is implied.

Joe clarified current code uses startTime. Attribute initializationTime subtraction ONLY to commit98fa19f6891160155fa57fccaa1cfbedf714d2a3; do not apply it to current deployment. TIMING.md updated; no SAAF/table/component added and no measurement-alignment pause. The actual AWS metadata authorization failure is the sole current stop.

'''
    for relative in ['deployment/HANDOFF.md','deployment/PROGRESS.md','deployment/rds-mysql-alignment/IMPLEMENTATION.md']:
        p=ROOT/relative; old=p.read_text(encoding='utf-8-sig'); header,body=old.split('\n',1)
        p.write_text(header+'\n\n'+text+body.lstrip('\n'),encoding='utf-8')
    for folder in [OUT,RECON,HISTORY]:
        (folder/'evidence-sha256.json').write_text(json.dumps({p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file() and p.name!='evidence-sha256.json'},indent=2)+'\n')
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
