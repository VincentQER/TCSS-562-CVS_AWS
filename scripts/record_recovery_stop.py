"""Local-only final STOP report and evidence hashes after read-only reconciliation."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-recovery-execution-20261127T021500Z'
RECON=ROOT/'test-output/rds-load-secret-reconciliation-20261127T030752Z'
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))

result=load(OUT/'recover-response.json'); helper=load(RECON/'helper-state.json')
prepare=load(RECON/'prepare-metadata.json'); newly_created=load(RECON/'load-metadata.json')
events=load(RECON/'events-GetSecretValue.json')
denied=[e for e in events if e.get('deniedResource')==newly_created['ARN']]
assert len(denied)==1 and denied[0]['errorCode']=='AccessDenied'
policy=load(RECON/'helper-policy.json')['PolicyDocument']
expected=load(ROOT/'deployment/rds-mysql-alignment/admin-helper/runtime-policy-recovery.REVIEW.json')
endpoint=json.loads(load(RECON/'endpoint.json')['VpcEndpoints'][0]['PolicyDocument'])
expected_endpoint=load(ROOT/'deployment/rds-mysql-alignment/admin-helper/endpoint-with-temporary.REVIEW.json')
summary={'status':'STOPPED_NO_RETRY','phase':'recover','failedStage':result['stage'],
    'helperUpdate':'ACCEPTED_ACTIVE_SUCCESSFUL_HASH_AND_CONFIG_VERIFIED','helperCodeSha256':helper['CodeSha256'],'helperRevisionId':helper['RevisionId'],
    'recoveryInspect':'RECOVERY_READY','recoverInvocations':1,'recoveryInspectInvocations':1,
    'loadSecretArn':newly_created['ARN'],'loadVersionIdsToStages':newly_created['VersionIdsToStages'],
    'prepareSecretArn':prepare['ARN'],'prepareVersionIdsToStages':prepare['VersionIdsToStages'],
    'prepareOverwrittenRotatedOrDeleted':False,'querySecret':'ABSENT_EXPLICIT_RESOURCE_NOT_FOUND',
    'failedOperation':'secretsmanager:GetSecretValue','failedRequestId':denied[0]['requestID'],
    'serviceDenialReason':'No identity-based policy allows the action',
    'preciseHistoricalConditionMismatchMechanism':'UNPROVEN; current tags match. Do not assume password mismatch or confirmed propagation delay.',
    'helperPolicyMatchesApprovedRepair':policy==expected,'endpointPolicyUnchanged':endpoint==expected_endpoint,
    'sqlDdlReached':False,'businessFunctionUpdatesSubmitted':0,'businessRoleUpdatesSubmitted':0,'prepareInvocations':0,'dataRounds':0,'timingSamples':0,
    'cleanup':'NOT_RUN_RESOURCES_PRESERVED','automaticRollback':'NOT_RUN','localRoundLockPresent':(ROOT/'.local-round.lock').exists(),
    'rdsFinalReadback':load(RECON/'rds-state.json'),'requestsCurrentlyRunning':False,
    'originalStopPreserved':True,'originalInitializeReplayed':False,'currentStop':str((OUT/'STOP.json').relative_to(ROOT)),
    'reconciliationDirectory':str(RECON.relative_to(ROOT))}
(OUT/'execution-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
text='''## Recovery helper deployed; recovery stopped on Load Secret read authorization - 2026-11-27 UTC

User authorized the reviewed recovery through a single1K and scoped cleanup. Exact admin and developer STS identities, RDS available target, helper role/owner/config/RevisionId, repaired policy/unchanged endpoint, final ZIP/JAR hashes, Prepare metadata/pinned version, missing Load/Query and unchanged four business functions all passed preflight. One helper UpdateFunctionCode accepted; Active/Successful and exact final Base64 hash vnrRmwtRXSOfPV1bry+zijr175syJw0MaurpmU4Jzso= verified. New RevisionId02c60e3b-fd07-40bd-9a5d-8869ef776284. Configuration/ownership remained matched; no role/endpoint recreation.

ONE recoveryInspect passed RECOVERY_READY: verified-identity TLSv1.3, approved RDS parameter/baseline fingerprint, no target schema/accounts, original Prepare ARN/version/owner and pinned in-memory credential read. ONE recover reused Prepare, acquired lock/rechecked guards, created only Load Secret, then STOPPED at RECOVERY_VERIFY_SECRET_LOAD. CompletedStages only SECRET:load; writesMayHaveCommitted=true, ddlMayHaveCommitted=false. No SQL schema/table/user/grant action reached; Query was not created. Original initialize was never replayed.

Read-only reconciliation: Load ARN arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/load-eGrJXH exists with sole AWSCURRENT version c7aa777b-d040-38f1-a776-1badf7a5b2c6, expected Project/InitializationId, no deletion. Prepare ARN/version unchanged. Query DescribeSecret explicitly ResourceNotFoundException. CloudTrail at02:59:56Z identifies Load GetSecretValue AccessDenied, request92b5a54f-5a0b-47ea-bc33-f217214b16b2, event232a2440-061a-389f-90b3-792b00e8daa4; reason no identity-based policy allows the action. DescribeSecret succeeded; pinned Prepare reads succeeded. This is retrieval authorization failure, before Load JSON/password comparison. Current repaired role and endpoint match review. Current correct tags do not establish historical authorization context; propagation versus other condition behavior remains unproven. Do not declare password mismatch or a proven propagation delay.

Stopped all writes immediately. No business/runtime role binding, endpoint update, four-function deployment, Prepare,1K or cleanup. RDS remains available with target configuration. Zero data/timing samples; no same-round configuration/timing report can be claimed. Helper/role/log/temporary endpoint statements and both application Secrets retained. No rollback, deletion, rotation, retry or lock removal. Execution completed; no request remains in flight. Old Aurora/packages/permissions/reports and original STOP are preserved.

Evidence: test-output/rds-recovery-execution-20261127T021500Z/execution-summary.json, safe per-call intents/receipts, helper acceptance, separate recovery responses and STOP; reconciliation test-output/rds-load-secret-reconciliation-20261127T030752Z includes metadata and filtered management events. Values were read only inside the authorized helper memory and never returned/logged/persisted to local evidence. Source receipt integration tests2 passed; original failed initialize response was not relabeled or overwritten.

Next continuation requires a reviewed path that recognizes BOTH existing Prepare and Load exact ARNs/versions, creates only missing Query, preserves all credentials and ownership, and separates new-Secret creation from later verified readback/DDL rather than assuming immediate tag-conditioned authorization. This is a proposal, not an applied repair or proven root-cause cure. First reconcile the read condition without initialize/recover probes; any new value-read checkpoint must be explicitly authorized. Current recover deliberately rejects existing Load and must not be replayed or have guards bypassed. Maintain paused state pending a user-directed diagnostic/recovery checkpoint.

'''
for relative in ['deployment/HANDOFF.md','deployment/PROGRESS.md','deployment/rds-mysql-alignment/IMPLEMENTATION.md','deployment/rds-mysql-alignment/admin-helper/secret-recovery.REVIEW.md']:
    p=ROOT/relative; old=p.read_text(encoding='utf-8-sig'); header,body=old.split('\n',1)
    p.write_text(header+'\n\n'+text+body.lstrip('\n'),encoding='utf-8')
for folder in [OUT,RECON]:
    (folder/'evidence-sha256.json').write_text(json.dumps({p.relative_to(folder).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob('*') if p.is_file() and p.name!='evidence-sha256.json'},indent=2)+'\n')
print(json.dumps(summary,indent=2))
