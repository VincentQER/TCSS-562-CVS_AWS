"""Local-only request-chain comparison and documented single-refresh recommendation."""
import datetime
import fnmatch
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/query-request-chain-20261127T043850Z'
EXECUTION=ROOT/'test-output/rds-metadata-continuation-20261127-01'
REVIEW=ROOT/'deployment/rds-mysql-alignment/admin-helper'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    events=load(OUT/'same-inspection-request-comparison.json')
    inline=load(OUT/'inline-0.json')['PolicyDocument']
    assert inline==load(EXECUTION/'exact-three-policy.json')
    role=load(OUT/'helper-role.json')['Role']; state=load(OUT/'helper-update-metadata.json')
    assert role['Arn']==state['Role']
    endpoint=json.loads(load(OUT/'endpoint.json')['VpcEndpoints'][0]['PolicyDocument'])
    assert endpoint==load(REVIEW/'endpoint-with-temporary.REVIEW.json')
    captures=load(OUT/'offline-sdk-serialization.json')['captures']
    comparisons={}
    for name,event in events.items():
        assert event is not None
        meta=load(OUT/(name+'-metadata.json')); arn=meta['ARN']
        grant=next(s for s in inline['Statement'] if s['Sid']=='ReadExact'+name.title()+'Version')
        c=grant['Condition']['StringEquals']; actual=event['requestFields']
        observed=event['requestParametersState']=='OBJECT'
        wire=next(r for r in captures if r['SecretId']==arn)
        allows=[]
        for statement in endpoint['Statement']:
            actions=statement['Action'] if isinstance(statement['Action'],list) else [statement['Action']]
            resources=statement['Resource'] if isinstance(statement['Resource'],list) else [statement['Resource']]
            if statement['Effect']=='Allow' and 'secretsmanager:GetSecretValue' in actions and any(fnmatch.fnmatchcase(arn,r) for r in resources):
                allows.append({'sid':statement.get('Sid'),'condition':statement.get('Condition')})
        assert allows
        for allow in allows:
            condition=allow['condition'] or {}
            principal=condition.get('ArnEquals',{}).get('aws:PrincipalArn')
            assert role['Arn'] in (principal if isinstance(principal,list) else [principal])
            assert condition.get('StringEquals',{}).get('aws:RequestedRegion')==event['awsRegion']
        assert 'ResourcePolicy' not in load(OUT/(name+'-resource-policy.json'))
        comparisons[name]={'callerRoleMatchesLiveHelper':event['sessionIssuer']['arn']==role['Arn'],
            'cloudTrailArnMatchesGrant':arn in event['resourceArns'] and arn==grant['Resource'],
            'cloudTrailRegionMatchesGrant':event['awsRegion']==c['aws:RequestedRegion'],
            'cloudTrailVersionIdMatchesGrant':actual['versionId']==c['secretsmanager:VersionId'] if observed else 'UNKNOWN_REQUEST_PARAMETERS_NULL',
            'cloudTrailVersionStageMatchesGrant':actual['versionStage']==c['secretsmanager:VersionStage'] if observed else 'UNKNOWN_REQUEST_PARAMETERS_NULL',
            'currentMetadataCurrentVersionMatchesGrant':meta['VersionIdsToStages']=={c['secretsmanager:VersionId']:['AWSCURRENT']},
            'offlineSdkConstructedFieldsMatchGrant':wire['VersionId']==c['secretsmanager:VersionId'] and wire['VersionStage']==c['secretsmanager:VersionStage'],
            'secretResourcePolicy':'NONE_RETURNED' if 'ResourcePolicy' not in load(OUT/(name+'-resource-policy.json')) else 'PRESENT_REQUIRES_REVIEW',
            'matchingEndpointAllowStatements':allows,'requestId':event['requestID'],'cloudTrailRequestParametersState':event['requestParametersState']}
    update=load(EXECUTION/'request-0032-exact-three-apply.json')['time']
    created=events['query']['sessionCreationDate']
    last_modified=state['LastModified']
    parse=lambda v:datetime.datetime.fromisoformat(v.replace('Z','+00:00'))
    assert parse(created)<parse(update) and parse(last_modified)<parse(update)
    plan=load(REVIEW/'helper-execution-refresh.REVIEW.json')
    (REVIEW/'helper-execution-refresh.request.REVIEW.json').write_text(json.dumps(plan['request'],indent=2)+'\n')
    summary={'status':'READ_ONLY_CHAIN_AUDIT_COMPLETE_NO_CLOUD_CHANGE','comparisons':comparisons,
        'policyMismatchProvenFromVisibleArnRegionVersionFields':False,'queryHistoricalVersionFields':'UNOBSERVABLE_IN_CLOUDTRAIL',
        'deployedArtifactAndOfflineSdkChecks':'MATCHED; not historical wire capture',
        'allThreeRoleSessionArnsEqual':len({e['caller']['arn'] for e in events.values()})==1,
        'allThreeVisibleSessionCreationDatesEqual':len({e['sessionCreationDate'] for e in events.values()})==1,
        'sessionCreatedAt':created,'queryPermissionUpdateSubmittedAt':update,'helperLastModifiedAt':last_modified,
        'documentedWorkflowGap':'Query permission was added after the visible session was issued, and no helper update followed the role permission addition.',
        'missingRequiredWorkflowStep':'AWS Lambda execution-role guidance calls for a trivial code/configuration update after adding permissions.',
        'rootCauseCertainty':'Concrete workflow gap; not proof of every internal authorization decision or a confirmed propagation-delay cause.',
        'oneProposedRepair':'Description-only update of existing helper with fresh RevisionId, to replace existing execution environments. No IAM/Secret/business change.',
        'repairApplied':False,'helperInvoked':False,'secretValuesRead':False,'policiesChanged':False,
        'officialBasis':'https://docs.aws.amazon.com/lambda/latest/dg/permissions-executionrole-update.html',
        'refreshReviewSha256':sha(REVIEW/'helper-execution-refresh.REVIEW.json'),
        'diagnosticOnlyRequestPlan':{'location':'AwsStore.readPinned; after marshalling and before transmission',
            'allowlistedFields':['stage','secretArn','versionId','versionStage','configuredRegion','endpointHost','attemptNumber'],
            'forbidden':['credentials','Authorization or security-token headers','Secret response/body/value','raw HTTP/auth debug','password hashes'],
            'noValueMode':'Capture only allowlisted request fields and deliberately stop before transport; no GetSecretValue reaches AWS.',
            'approvalNeeded':'Any helper code update/invocation; not executed by this audit.',
            'limitation':'Cannot reconstruct the already failed historical wire request. If refreshed actual request still fails with matching fields, use the exact AWS request ID bundle rather than further guessed grants.'}}
    (OUT/'request-chain-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    report='''# Exact Query GetSecretValue request-chain audit

Read-only audit; no IAM/function/Secret change, helper invocation, value read, DDL or data test. Collector identity is the administrator user; the service caller below is the Lambda assumed role, not the collector.

## Actual request comparison

All three service events are GetSecretValue, secretsmanager.amazonaws.com, account803964124311/us-east-2/vpce-0af3bbbb027193da6 at04:15:07Z. Caller ARN is arn:aws:sts::803964124311:assumed-role/tcss562-sync-rds-admin-once-role/tcss562-sync-rds-admin-once; issuer is the live helper execution role arn:aws:iam::803964124311:role/tcss562-sync-rds-admin-once-role. Principal ID and visible session creation04:14:46Z match. Do not treat matching role-session names alone as unique execution-environment identity.

| Request | Actual Secret ARN suffix | CloudTrail VersionId | VersionStage | Result |
| --- | --- | --- | --- | --- |
| b99ffb5a-c6fa-45ac-bc37-9861ea3eac0d | prepare-MiGVgc | ef9ad278-9898-36bb-8b7c-6bf91bf45470 | AWSCURRENT | Success |
| f2a423aa-87fc-420a-a012-2ada2c38ec9e | load-eGrJXH | c7aa777b-d040-38f1-a776-1badf7a5b2c6 | AWSCURRENT | Success |
| 5c14712b-3574-4a65-8cd4-2ed3538baf59 | query-MpoX5t | UNKNOWN | UNKNOWN | AccessDenied; no identity-based policy allows the action |

Full ARNs are retained directly in CloudTrail resources for ALL three, including failed Query. Query requestParameters is explicitly NULL; it does NOT demonstrate absent VersionId/VersionStage. There are no additionalEventData keys supplying missing conditions. All three show SDK Java2.57.12, TLSv1.3, TLS_AES_128_GCM_SHA256 and host secretsmanager.us-east-2.amazonaws.com. Query version/stage cannot be asserted from CloudTrail alone.

## Policies and deployed request construction

Fresh inventory finds one inline RdsAdminOnceRuntime, no attached managed policies/boundary, unchanged Lambda trust/role ID. Current policy exactly matches receipt-generated phase B: each application value grant uses its exact ARN, Ohio, fixed VersionId and AWSCURRENT; master has its own exact grant. No creation/tagging rights and no wildcard application value read. Only explicit Deny is ENI administration from helper code, not Secrets access. All three Secret resource-policy APIs returned no policy. Metadata/owners/single current versions match the grants. Endpoint matches the original reviewed4 statements and has the same helper-principal/region/name-pattern Allow covering all three; no Query-only extra condition or explicit Deny. Same enabled AWS-managed KMS key and account/ViaService policy apply; no additional KMS privilege is justified. Current policy observations cannot reconstruct the service's internal historical policy view or any unlogged session restrictions.

Live CodeSha256 equals the local frozen ZIP, JAR hash and frozen source evidence. Bytecode confirms SecretId, VersionId, AWSCURRENT and regionUS_EAST_2 construction in readPinned. Offline testing with that exact JAR, anonymous identity and a fake transport that cannot contact AWS captured all three JSON fields, correct values/host/POST for each pin. It used no real credentials/Secret values or AWS requests. This rules out an observed local marshalling omission; it is NOT capture of the historical failed Query wire body. No visible ARN/region mismatch was found; successful requests' versions match; failed Query's historical version fields remain unknown.

## Specific workflow gap and one repair

Visible session was created04:14:46Z. Query permission-update request began04:14:58.257963Z; readback matched before inspection04:15:05Z. Helper LastModified remains04:05:49Z with unchanged RevisionId0ed3476c-d39c-4913-9dda-5431717c68ae. There was NO helper update after adding Query permission. AWS explicitly directs a trivial code/configuration update after adding execution-role permissions to replace running instances with outdated credentials: https://docs.aws.amazon.com/lambda/latest/dg/permissions-executionrole-update.html . Our sequence omitted that documented step. This is an evidenced workflow mismatch, not a proven request-field mismatch or proof of a particular propagation/cache mechanism.

Propose only a Description update to the existing helper, with fresh identity/RevisionId/config/hash and frozen three-Secret policy checks. Request/review files: deployment/rds-mysql-alignment/admin-helper/helper-execution-refresh{.request}.REVIEW.json. No IAM policy, role, endpoint, code, runtime, environment, memory, VPC, Secret or business-function change. Wait for Active/Successful/new RevisionId and verify operational configuration unchanged. No arbitrary wait duration guarantees readiness. Only with subsequent explicit authorization, invoke ONE existing inspectExactRecovery using the same three pins; require all3 successful reads, matching parameters and a new CloudTrail visible session creation after the grant, then allow first resumeExactRecovery/DDL and the reviewed downstream sequence. Do not create Query or run old initialize/recover again. No refresh or invocation occurred in this audit.

## Safe diagnostics if direct request evidence is still required

A single instrumentation point in readPinned can allowlist ARN/version/stage/region/host/attempt, exclude all headers, authentication data and response values, and deliberately abort before HTTP transmission. That mode reads NO Secret content and sends no GetSecretValue. It requires separately approved helper code update and one diagnostic invocation; only the offline equivalent was executed here. It cannot recover missing fields from a past event. For a subsequent authorized live inspection, correlate safe request metadata, AWS request ID and new session date; if still denied with matching fields, preserve a support-ready bundle and request AWS-side evaluation rather than add guessed permissions. No diagnostic code was deployed or service request retried.
'''
    (OUT/'REQUEST_CHAIN.md').write_text(report,encoding='utf-8')
    for folder in [OUT]:
        (folder/'evidence-sha256.json').write_text(json.dumps({p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file() and p.name!='evidence-sha256.json'},indent=2)+'\n')
    print(json.dumps({'queryVersionFields':'UNKNOWN_IN_HISTORICAL_EVENT','currentRoleAndEndpoint':'MATCHED','offlineSerialization':'PASSED_NO_NETWORK',
        'sessionCreated':created,'policyUpdateSubmitted':update,'helperLastModified':last_modified,'documentedRefreshMissing':True,
        'refreshApplied':False,'summary':str(OUT/'request-chain-summary.json')},indent=2))

if __name__=='__main__': main()
