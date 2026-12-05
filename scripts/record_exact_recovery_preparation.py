"""Local-only preparation report, source provenance and existing document updates."""
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-admin-helper-exact-staged-20261127'
AUDIT=ROOT/'test-output/helper-effective-permissions-20261127T031228Z'
VALIDATION=ROOT/'test-output/exact-policy-validation-20261127T035313Z'
REVIEW=ROOT/'deployment/rds-mysql-alignment/admin-helper'
SOURCE=ROOT/'test-output/joe-saaf-reference-98fa19f6891160155fa57fccaa1cfbedf714d2a3'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    current=load(AUDIT/'inline-0.json')['PolicyDocument']
    assert current==load(REVIEW/'runtime-policy-recovery.REVIEW.json')
    assert load(AUDIT/'inline-names.json')['PolicyNames']==['RdsAdminOnceRuntime']
    assert not load(AUDIT/'attached.json')['AttachedPolicies']
    assert 'PermissionsBoundary' not in load(AUDIT/'role.json')['Role']
    assert 'AWSOrganizationsNotInUseException' in (AUDIT/'organization.stderr.txt').read_text()
    manifest=load(OUT/'package/sha256-manifest.json')
    result={'status':'LOCAL_REVIEW_READY_CLOUD_RECOVERY_PAUSED','iamChangesApplied':False,'helperUploadedOrInvoked':False,
        'secretValuesRead':False,'sqlExecuted':False,'businessDeploymentOrTest':False,
        'completeEnumerableRolePoliciesCollected':True,'historicalEffectiveConditionState':'NOT_FULLY_OBSERVABLE',
        'historicalPrepareSuccessLoadFailureMechanism':'UNPROVEN; no propagation or password mismatch assumption',
        'policyReview':'deployment/rds-mysql-alignment/admin-helper/runtime-policy-exact-existing.REVIEW.json',
        'policyReviewSha256':sha(REVIEW/'runtime-policy-exact-existing.REVIEW.json'),
        'javaTests':145,'pythonExactPolicyAndReceiptTests':6,'iamCustomSimulationCases':6,
        'policyValidationFindings':load(VALIDATION/'validate.json')['findings'],'package':manifest,
        'futureStages':['Exact existing Prepare/Load grants','Upload helper once with RevisionId guard','stageQuerySecret once; stop at service acknowledgement',
            'Administrator verifies actual Query metadata and grants exact ARN/version; removes CreateSecret/TagResource','inspectExactRecovery once','resumeExactRecovery once after acceptance'],
        'oldInitializeAndRecoverMustNotBeReplayed':True,'allFailureEvidencePreserved':True}
    (OUT/'preparation-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    for name in ['LoadHandler.java','DispatcherHandler.java']:
        source=ROOT/'test-output/joe-source-98fa19f6891160155fa57fccaa1cfbedf714d2a3/s3-sqs-event-control-flow/src/main/java/com/passakornsdev/tlq/csv'/('load' if name.startswith('Load') else 'transform')/name
        shutil.copy2(source,SOURCE/name)
    shutil.copy2(ROOT/'test-output/joe-source-98fa19f6891160155fa57fccaa1cfbedf714d2a3/s3-sqs-event-control-flow/src/main/java/com/passakornsdev/tlq/csv/query/PaymentQueryRepository.java',SOURCE/'PaymentQueryRepository.java')
    source_manifest={'repository':'https://github.com/passakornsdev/tlq-pipeline-with-aws','commit':'98fa19f6891160155fa57fccaa1cfbedf714d2a3',
        'scope':'S3/SQS source only; NOT verified deployed 5M code, actual schema or memory','sha256':{p.name:sha(p) for p in SOURCE.glob('*.java')}}
    (SOURCE/'source-manifest.json').write_text(json.dumps(source_manifest,indent=2)+'\n')
    text='''## Exact Secret authorization and staged recovery prepared; cloud paused - 2026-11-27 UTC

This turn performed ONLY authorized metadata/policy/event reads and local implementation/tests/build. No IAM/resource modification, helper upload/invocation, Secret-value read, DDL, business deployment, Prepare, data test or cleanup. Old STOP records/reports/resources remain untouched. Complete enumerable helper role policy audit: one inline policy, no attached/boundary, account explicitly not in Organizations, no Secret resource policies, unchanged endpoint and same AWS-managed KMS key/policy. Historical Prepare success and Load denial used the same session/region/endpoint; denied requestParameters are null. Current explicitly supplied tag contexts simulate allowed for both, not proof of historical service context or propagation delay. Evidence test-output/helper-effective-permissions-20261127T031228Z.

New unapplied phase-A policy runtime-policy-exact-existing.REVIEW.json (SHA2569a90bad5f59f36a75ee6e463725fa0c676dbb06e2e5f4d7805918a9a3375bb6c) replaces tag-conditioned reads with exact Prepare/Load ARNs AND pinned VersionId/AWSCURRENT/Ohio conditions; no wildcard Secret reads. Metadata scope narrowed; creation narrowed to missing Query only. Master/log/ENI constraints retained; endpoint/KMS/business roles unchanged. Access Analyzer no findings and6 read-only simulations passed (two correct grants, four denials). Query full exact policy/events can only be generated from its actual acknowledged creation receipt; template is not applicable. Phase-B removes all helper Secret creation/tagging permissions.

New stageQuerySecret creates only missing Query and returns ARN/version then ends without Query Describe/Get or DDL; administrator must verify metadata, add its exact read grant and read back the policy before inspectExactRecovery. Independent inspectExactRecovery then reads all pinned credentials only in helper memory without writes; resumeExactRecovery reuses all three persisted credentials and executes only unchanged guarded canonical schema/accounts/grants. No overwrite/rotation/deletion/replay. Exact recovery receipt lineage preserves all original failed initialize/recover records. Legacy controllers/operations are not the new execution path.

Final local package test-output/rds-admin-helper-exact-staged-20261127/package: ZIP b079144800906d4d532e3b00336e543e2b689a2ca0f8c54fdf5fa962b7080995; Base64 sHkUSACQbU1TLjsAM25UPitomiyg+MVP31+pYrcICZU=; JAR5205126958fcb1861dfdcfe6ec218308331168138033f18e9b4cdba754ace7e5. Java145/Python6 tests and packaged guard/JDBC/SDK smoke passed. Only production RdsAdminOnceHandler changed from prior helper; business package and custom timing unchanged. See existing admin-helper/secret-recovery.REVIEW.md for complete minimal policies and consolidated future steps. Await approval; real RDS1K and timing samples remain0.

Secondary SAAF reference audit completed for Joe pinned commit98fa19f6891160155fa57fccaa1cfbedf714d2a3, not verified5M deployment. Inspector constructor startTime is epoch-ms; runtime uses wall-clock difference at finish; endTime separately sampled then mapped to UTC DATETIME(3). Recorder calls finish BEFORE logging and metric DB connection/INSERT, so reported runtime excludes those metric persistence costs. Pinned Load latency uses static initializationTime minus per-message send timestamp, not invocation startTime; warm reuse/last-message overwrite prevents direct equivalence to our per-batch T2-T1. Our handler durations remain monotonic/custom, not SAAF. Detailed sources/units/boundaries in TIMING.md and test-output/joe-saaf-reference-98fa19f6891160155fa57fccaa1cfbedf714d2a3. Newly named attachments/5M reports were not readable in this session; actual deployment/schema/memory remains unverified. No SAAF/table or larger test added.

'''
    for relative in ['deployment/HANDOFF.md','deployment/PROGRESS.md','deployment/rds-mysql-alignment/IMPLEMENTATION.md']:
        p=ROOT/relative; old=p.read_text(encoding='utf-8-sig'); header,body=old.split('\n',1)
        p.write_text(header+'\n\n'+text+body.lstrip('\n'),encoding='utf-8')
    for folder in [OUT,AUDIT,VALIDATION,SOURCE]:
        (folder/'evidence-sha256.json').write_text(json.dumps({p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file() and p.name!='evidence-sha256.json'},indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__': main()
