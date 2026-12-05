"""Finalize successful saved RDS release evidence/docs locally. Never calls AWS or SQL."""
import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-helper-refresh-execution-20261127-01'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    assert load(OUT/'refreshed-release-complete.json')['status']=='PASSED' and not (OUT/'STOP.json').exists()
    run_dir=Path(load(OUT/'test-complete.json')['runDirectory']); summary=load(run_dir/'summary.json')
    timing=load(OUT/'timing-comparison.json'); independent=load(OUT/'independent-rds-verification.json')
    raw=[json.loads(line) for line in (run_dir/'timing.jsonl').read_text().splitlines() if line.strip()]
    overall=load(run_dir/'responses/query-overall.json')['results']
    assert overall==[{'record_count':998,'total_amount':'14493.04'}]
    assert independent['status']=='PASSED' and len(raw)==13 and summary['status']=='PASSED'
    assert summary['successfulLoadBatches']==5 and sum(s['stage']=='prepare-round' for s in summary['steps'])==1
    assert timing['handoffLatencyMs']['missingOrInvalidCount']==timing['handoffLatencyMs']['negativeCount']==0
    config=load(OUT/'actual-runtime-config.json')
    assert all(v['before']==v['after'] for v in config['functions'].values()) and config['database']['before']==config['database']['after']
    history=load(OUT/'final-readonly/successful-secret-request-history.json')
    helper=[e for e in history if e['roleName']=='tcss562-sync-rds-admin-once-role']
    assert len(helper)==8 and not any(e['errorCode'] for e in helper)
    parse=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
    assert all(parse(e['sessionCreationDate'])>parse('2026-11-27T04:14:58.257963+00:00') for e in helper)
    pins=load(OUT/'resumeExactRecovery-response.json')['pinnedSecretVersions']
    arns=load(OUT/'resumeExactRecovery-response.json')['applicationSecretArns']
    for role in ('prepare','load','query'):
        actual=[e for e in helper if e['secretId']==arns[role]]
        assert len(actual)==2 and all(e['versionId']==pins[role] and e['versionStage']=='AWSCURRENT' for e in actual)
    grant_times={}
    for p in OUT.glob('request-*.json'):
        r=load(p)
        if r['name'].startswith('add-runtime-own-secret-'): grant_times[r['name'].removeprefix('add-runtime-own-secret-')]=r['time']
    app_names={'prepare':'tcss562-sync-prepare-round-role','load':'tcss562-sync-load-exec','query':'tcss562-sync-query-exec'}
    app_evidence={}
    for role,name in app_names.items():
        calls=[e for e in history if e['roleName']==name]
        app_evidence[role]={'matchingHistoricalCalls':len(calls),'permissionUpdateSubmittedAt':grant_times[role],
            'visibleSessionCreationDates':sorted({e['sessionCreationDate'] for e in calls}),
            'allObservedCallsSucceeded':all(not e['errorCode'] for e in calls),
            'allObservedSessionsAfterPermissionAddition':all(parse(e['sessionCreationDate'])>parse(grant_times[role]) for e in calls),
            'observedOnlyOwnSecret':all(e['secretId']==arns[role] for e in calls)}
    result={'status':'PASSED_SINGLE_RDS_1K_RECOVERY_DEPLOYMENT_CLEANUP','runId':summary['runId'],'runDirectory':str(run_dir.relative_to(ROOT)),
        'administratorIdentity':'arn:aws:iam::803964124311:user/tcss562-admin','clientIdentity':'arn:aws:iam::803964124311:user/tlq-dev','region':'us-east-2',
        'helperRefresh':load(OUT/'helper-refresh-complete.json'),'helperNewVisibleSessionCreationDates':sorted({e['sessionCreationDate'] for e in helper}),
        'helperSuccessfulHistoricalSecretReads':len(helper),'fixedVersionReadsEach':2,'allThreeSecretsPreservedWithoutRotation':True,
        'firstDdlRecovery':'EXACT_RECOVERED_COMPLETE','oldInitializeOrRecoverInvoked':False,'newSecretCreatedThisExecution':False,
        'businessCodeDeployedTo':['transform','prepare-round','load','query'],'businessCodeSha256':'lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=',
        'applicationExecutionRoleRefreshEvidence':app_evidence,'correctness':{'status':'PASSED_FULL_INDEPENDENT_CSV_DECIMAL_GROUP_COMPARISON','records':998,'amount':'14493.04',
            'groups':{k:v['groupsChecked'] for k,v in independent['queries'].items()}},
        'prepareInvocations':1,'rounds':1,'batches':[200,200,200,200,198],'clientConcurrency':1,'loadAutomaticallyRetried':False,
        'timingInstrumentation':'CUSTOM_HANDLER_TIMESTAMPS_NOT_SAAF','functionProcessingMs':timing['functionProcessingMs'],'handoffLatencyMs':timing['handoffLatencyMs'],
        'durationsMs':{k:summary[k] for k in ['roundPreparationThroughFinalQueryElapsedMs','preparationHttpThroughFinalQueryElapsedMs','rdsReadinessElapsedMs','preparationElapsedMs','preparationRequestElapsedMs','tlqElapsedMs']},
        'durationBoundaries':{'roundPreparationThroughFinalQueryElapsedMs':'Client preparation-start through final Query validation; includes readiness/authentication/Prepare/client orchestration; excludes batching, helper setup/deployment and independent correctness verification.',
            'preparationHttpThroughFinalQueryElapsedMs':'Prepare HTTP request start through final Query validation; excludes pre-request readiness/authentication.',
            'preparationElapsedMs':'Prepare-reported server preparation, including connection/checks/DDL.',
            'tlqElapsedMs':'Successful Prepare acknowledgement/validation through final Query validation.'},
        'configurationBeforeAfterMatched':True,'actualRuntimeConfiguration':config,'cleanup':load(OUT/'cleanup-complete.json'),
        'finalRds':load(OUT/'final-readonly/new-rds-final.json'),'oldAuroraPreserved':load(OUT/'final-readonly/old-aurora-preserved.json'),
        'oldAuroraStartedOrModifiedByThisExecution':False,'helperLogGroupPreserved':load(OUT/'final-readonly/retained-helper-log-group.json'),
        'oldResourcesReportsRollbackPackagesAndPermissionsPreserved':True,'localRoundLockPresent':(ROOT/'.local-round.lock').exists(),'requestsInFlight':False,
        'limitations':['One functional/timing probe, not a repeated or formal benchmark','Cross-environment clock offset remains unmeasured; handoff includes runtime/client/HTTP/scheduling, not pure network/SQS wait',
            'No SAAF integration or timing table; startup/cache effects not separated','Joe actual deployment parameters/memory not verified; legacy settings approval flag is not such evidence'],
        'rawTimingSha256':sha(run_dir/'timing.jsonl'),'independentVerificationSha256':sha(OUT/'independent-rds-verification.json')}
    (OUT/'execution-summary.json').write_text(json.dumps(result,indent=2)+'\n')
    stats=timing['functionProcessingMs']; h=timing['handoffLatencyMs']; durations=result['durationsMs']
    table='\n'.join(f"| {stage.title()} | {stats[stage]['sampleCount']} | {stats[stage]['min']:.3f} | {stats[stage]['max']:.3f} | {stats[stage]['avg']:.3f} | 0 |" for stage in ('transform','load','query'))
    report=f'''# Single RDS 1K release result

Status PASSED. Run {summary['runId']}; explicit account803964124311/us-east-2, administrator tcss562-admin and client tlq-dev. Exactly one round/one Prepare, serial200 (200/200/200/200/198), no Load retry. No larger or repeated benchmark.

## Recovery and deployment

Description-only helper refresh accepted; code/role/permissions/environment/VPC/runtime/memory/timeout unchanged. All3 pinned reads passed. Actual CloudTrail helper session creation04:56:40Z is later than the Query grant04:14:58Z; all8 helper reads succeeded (master2, each application pin2) with actual VersionId/AWSCURRENT fields. First resumeExactRecovery passed canonical schema/accounts/grants/TLS verification without Secret mutation. The documented refresh omission was corrected; this successful controlled change does not reconstruct every internal decision behind earlier denials.

Existing4 business functions now have approved code SHA lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=. Prepare/Load/Query have new RDS own-Secret/runtime bindings; roles unchanged, original permissions preserved. Code/config updates occurred after role grants and before any business invocation. Source and actual-session evidence retained.

## Correctness and raw timing

Independent source CSV/Decimal comparison checked EVERY overall/state/hospital group:998 rows,14493.04, groups1/36/1. Raw timing.jsonl13 records and matching round/batch/T1/T2 retained, no missing/invalid samples and no negative handoff. Values below are milliseconds, rounded for display only.

| Function | Samples | Min | Max | Avg | Missing/failed |
| --- | --- | --- | --- | --- | --- |
{table}
| Handoff T2-T1 | 5 | {h['min']:.3f} | {h['max']:.3f} | {h['avg']:.3f} | 0; negative0 |

Round preparation-start through final Query validation: {durations['roundPreparationThroughFinalQueryElapsedMs']:.3f}ms. It includes readiness/authentication/Prepare and client orchestration, excludes batching/helper setup/deployment/post-round independent verification. Prepare HTTP start through final Query: {durations['preparationHttpThroughFinalQueryElapsedMs']:.3f}ms. Readiness check: {durations['rdsReadinessElapsedMs']:.3f}ms. Prepare server work: {durations['preparationElapsedMs']:.3f}ms; its HTTP round trip: {durations['preparationRequestElapsedMs']:.3f}ms. Post-Prepare TLQ: {durations['tlqElapsedMs']:.3f}ms. These distinct boundaries are not silently interchangeable or necessarily additive.

Actual before/after configuration matches: all4 functions512MiB/java21/x86_64/timeout30s. Client concurrency1/serial. Reserved concurrency Prepare1, Load2, Query2; Transform has no configured reservation (do not call it reserved1). RDS MySQL8.4.11/db.m7g.xlarge/SingleAZ/20GiB gp3/3000IOPS/125MiBps/default.mysql8.4 in-sync/private/encrypted/available. Safe actual readbacks and hashes are saved with this run. Actual global SQL mode NO_ENGINE_SUBSTITUTION; JDBC session STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION; utf8mb4/utf8mb4_0900_ai_ci/UTC and verified-identity TLS evidence retained. Do not claim these match unverified Joe deployment values; settings-approval-scope.json explicitly records that limitation.

Custom handler monotonic durations/UTC T1-T2, NOT SAAF. Handoff contains response/client/auth/request/scheduling overhead, not pure network or SQS wait; cross-environment clock offset unmeasured. Single probe, startup/cache effects not separated, not an index-matched/repeated formal comparison. Old Aurora timing is not this RDS result.

## Final state and cleanup

Helper function and temporary role deletion explicitly verified by ResourceNotFound/NoSuchEntity. Removed only recorded2 temporary endpoint Sids; original2 plus permanent3 application statements remain. Three app Secrets/versions/runtime authorizations preserved; helper log group retained7days. Shared ENIs/VPC/subnets/SGs/endpoint/master key never deleted. All4 applications Active/Successful; new RDS available, old Aurora retained (readback available; no start/modify call by this execution). Old reports/STOPs/rollback packages/authorizations retained. No round lock or request remains active. No new AWS components/SAAF/timing table.

Evidence: execution-summary.json, independent-rds-verification.json, actual-runtime-config.json, timing-comparison.json, final-readonly/, original safe request receipts, and runs/{summary['runId']}/timing.jsonl. Raw timing SHA256 {result['rawTimingSha256']}.
'''
    (OUT/'FINAL_REPORT.md').write_text(report,encoding='utf-8')
    note=f'''## LIVE RDS recovery, deployment, single1K and cleanup PASSED - 2026-11-27 UTC

This is the CURRENT live checkpoint and supersedes older not-deployed/not-tested/paused notes below, which remain as dated history. Evidence/report test-output/rds-helper-refresh-execution-20261127-01/FINAL_REPORT.md and execution-summary.json. Run {summary['runId']}.

Explicit admin/client identities verified. Authorized helper Description-only update succeeded, all other code/config/permissions unchanged; new RevisionIdcdb97ad7-0a01-4c30-8c1b-b508a479955d. ONE inspectExactRecovery passed all3 fixed Secret reads; first ONE resumeExactRecovery passed schema/users/SQL grants/verified TLS. No Secret created/overwritten/rotated/deleted in this execution and no old initialize/recover replay. Historical CloudTrail now directly shows all8 helper reads succeeded and session creation04:56:40Z after Query grant04:14:58Z, with actual application VersionId/AWSCURRENT fields. This validates the refreshed path without proving every earlier internal denial mechanism.

Deployed reviewed application ZIP9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a to existing Transform/Prepare/Load/Query; all CodeSha256 lJa6D+qH2AidFqbt9PDzRGWPfDFivctesYM/D+QiRWo=. Updated only approved RDS database environment for Prepare/Load/Query; roles/URLs/network unchanged. Added exact own-Secret runtime permissions and3 permanent endpoint bindings; retained all old grants. Each changed application role was followed by approved code/config refresh before validation/invocation. Future role permission additions must include this refresh gate.

Exactly ONE real1K: Prepare1, batches200/200/200/200/198, serial client concurrency1, no Load retry. Full independent CSV/Decimal comparison PASSED998/14493.04 and ALL groups1/36/1. Raw timing13 records, samples Transform5/Load5/Query3, handoff5; no missing/invalid/negative samples. Processing ms Min/Max/Avg: Transform70.935/526.462/193.083; Load540.239/7044.785/2018.290; Query359.556/6301.374/2349.626. Handoff2452/3684/2723.8ms. Round preparation-start through final Query validation66227.369ms (includes readiness/auth/Prepare); Prepare HTTP start through final Query55902.955ms; Prepare server6180.878294ms, HTTP7759.323ms; post-Prepare TLQ48005.736ms. Helper bootstrap/deployment, batching and independent verification outside round boundaries. Preserve every original field and raw record.

Actual before/after configuration matched: all4 functions512MiB/java21/x86_64/timeout30s, reserved Prepare1/Load2/Query2, Transform unreserved; do not equate these caps to observed client concurrency. RDS mysql8.4.11/db.m7g.xlarge/SingleAZ/20GiB gp3/3000IOPS/125MiBps/default.mysql8.4 in-sync/private/encrypted/available. Global SQL mode NO_ENGINE_SUBSTITUTION; JDBC STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION; utf8mb4/utf8mb4_0900_ai_ci/UTC/TLS verified. Actual readbacks saved with run. Legacy joeSettingsMatched approval flag is NOT evidence of Joe actual deployment equivalence; settings-approval-scope records joeActualDeployedParametersVerified=false/formalBenchmark=false.

Ownership-scoped cleanup PASSED: deleted only temporary helper function/inline policy/role and exact2 temporary endpoint statements; explicit function ResourceNotFound/role NoSuchEntity confirmed. Preserve3 application Secrets/versions and runtime grants, original resources/endpoint/logs, helper log group7days, old Aurora (currently available; no start/modify action by this execution), all old reports/STOPs/rollback packages/shared ENIs. All4 business functions Active/Successful; no lock or request active. No new components, repeated/larger run, SAAF or timing table. This is ONE functional/timing probe, not a formal/repeated benchmark; startup/cache effects not separated, cross-environment clock skew unmeasured, handoff includes client/HTTP/scheduling and is not pure network/SQS wait. Old Aurora timings must not be relabeled RDS.

'''
    for relative in ['deployment/HANDOFF.md','deployment/PROGRESS.md','deployment/rds-mysql-alignment/IMPLEMENTATION.md','deployment/rds-mysql-alignment/admin-helper/secret-recovery.REVIEW.md','deployment/TIMING.md','deployment/TIMING_DEPLOYMENT.md']:
        p=ROOT/relative; old=p.read_text(encoding='utf-8-sig'); header,body=old.split('\n',1)
        p.write_text(header+'\n\n'+note+body.lstrip('\n'),encoding='utf-8')
    (OUT/'evidence-sha256.json').write_text(json.dumps({p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='evidence-sha256.json'},indent=2)+'\n')
    print(json.dumps({'status':result['status'],'runId':result['runId'],'correctness':result['correctness'],'durationsMs':result['durationsMs'],
        'newHelperSession':result['helperNewVisibleSessionCreationDates'],'applicationSessionEvidence':app_evidence,'cleanup':result['cleanup'],
        'rawTimingSha256':result['rawTimingSha256'],'report':str(OUT/'FINAL_REPORT.md')},indent=2))

if __name__=='__main__': main()
