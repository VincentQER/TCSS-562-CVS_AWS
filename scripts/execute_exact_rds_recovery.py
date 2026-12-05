"""Explicitly authorized staged exact-ARN recovery, deployment, ONE 1K and scoped cleanup."""
import argparse
import datetime
from pathlib import Path
import shutil
import sys
from execute_rds_release import ROOT, REVIEW, APP, FUNCTION, ROLE, REGION, ACCOUNT, CREATE_QUERY, digest, load, require
from execute_rds_recovery import Recovery
import prepare_exact_secret_policy as exact

PACKAGE=ROOT/'test-output/rds-admin-helper-exact-staged-20261127/package'
PREVIOUS=ROOT/'test-output/rds-recovery-execution-20261127T021500Z'
ORIGINAL=ROOT/'test-output/rds-resume-20261127T002052Z'
SHA='b079144800906d4d532e3b00336e543e2b689a2ca0f8c54fdf5fa962b7080995'
CODE='sHkUSACQbU1TLjsAM25UPitomiyg+MVP31+pYrcICZU='
OLD='vnrRmwtRXSOfPV1bry+zijr175syJw0MaurpmU4Jzso='

class ExactRelease(Recovery):
    def packages(self):
        require(digest(PACKAGE/'lambda-rds-admin-exact-staged.zip')==SHA,'ZIP_HASH_MISMATCH')
        require(digest(PACKAGE/'rds-admin-exact-staged.jar')=='5205126958fcb1861dfdcfe6ec218308331168138033f18e9b4cdba754ace7e5','JAR_HASH_MISMATCH')
        require(digest(REVIEW/'runtime-policy-exact-existing.REVIEW.json')=='9a90bad5f59f36a75ee6e463725fa0c676dbb06e2e5f4d7805918a9a3375bb6c','POLICY_REVIEW_HASH_MISMATCH')
        require(load(REVIEW/'runtime-policy-exact-existing.REVIEW.json')==exact.policy(),'POLICY_GENERATOR_DRIFT')
        for name,sha in {'lambda-rds-gp3.zip':'9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a',
                         'client-sync-tlq-rds-gp3.jar':'0cf418ac31ebb90b1f4031e5889174499410445cdb8210bf9c93633e061f6bed'}.items():
            require(digest(APP/name)==sha,'APPLICATION_ARTIFACT_MISMATCH')

    def secret_metadata(self,role,arn,version):
        meta=self.aws('metadata-'+role,['secretsmanager','describe-secret','--secret-id',arn])
        require(meta['ARN']==arn and meta['Name']=='tcss562-sync/rds-v1/'+role
            and meta.get('VersionIdsToStages')=={version:['AWSCURRENT']} and not meta.get('RotationEnabled')
            and not meta.get('DeletedDate') and {t['Key']:t['Value'] for t in meta['Tags']}==self.config['Tags']
            and meta.get('KmsKeyId')=='alias/aws/secretsmanager','SECRET_METADATA_DRIFT_'+role)
        return meta

    def bootstrap(self):
        self.packages(); require(not (ROOT/'.local-round.lock').exists(),'UNRESOLVED_ROUND_LOCK')
        self.identity('tcss562-admin','tcss562-admin'); self.identity('tcss562-dev','tlq-dev')
        self.database('target-before-exact-recovery'); self.ownership()
        names=self.aws('helper-inline-names',['iam','list-role-policies','--role-name',ROLE])
        attached=self.aws('helper-attached',['iam','list-attached-role-policies','--role-name',ROLE])
        require(names['PolicyNames']==['RdsAdminOnceRuntime'] and not attached['AttachedPolicies'],'HELPER_POLICY_SET_DRIFT')
        before=self.aws('policy-before',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(before==load(REVIEW/'runtime-policy-recovery.REVIEW.json'),'POLICY_BEFORE_IMAGE_MISMATCH')
        self.save('policy-before.json',before)
        require(self.endpoint()==load(REVIEW/'endpoint-with-temporary.REVIEW.json'),'ENDPOINT_DRIFT')
        current=self.function(FUNCTION); self.check_helper(current,OLD)
        require(current['RevisionId']=='02c60e3b-fd07-40bd-9a5d-8869ef776284','HELPER_REVISION_DRIFT')
        self.save('helper-before.json',current)
        concurrent=self.aws('helper-concurrency',['lambda','get-function-concurrency','--function-name',FUNCTION])
        require(concurrent.get('ReservedConcurrentExecutions')==1,'HELPER_CONCURRENCY_DRIFT')
        for role,(arn,version) in exact.PINS.items(): self.secret_metadata(role,arn,version)
        query=self.aws('query-absence',['secretsmanager','describe-secret','--secret-id','tcss562-sync/rds-v1/query'],absent=('ResourceNotFoundException',))
        require(query is None,'UNEXPECTED_QUERY_SECRET_STOP')
        baseline=load(ORIGINAL/'functions-before.json')
        for suffix,old in baseline.items(): require(self.function('tcss562-sync-'+suffix)==old,'BUSINESS_FUNCTION_DRIFT_'+suffix)
        for name in ('functions-before.json','creation-receipt.json'): shutil.copy2(ORIGINAL/name,self.out/name)
        self.save('exact-lineage.json',{'previousRecoveryDirectory':str(PREVIOUS),'previousStopSha256':digest(PREVIOUS/'STOP.json'),
            'originalDirectory':str(ORIGINAL),'originalStopSha256':digest(ORIGINAL/'STOP.json'),'oldStopsAndResponsesPreserved':True})
        return current

    def apply_policy(self,label,policy,expected_before):
        live=self.aws(label+'-before',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(live==expected_before,'POLICY_DRIFT_BEFORE_'+label)
        self.aws(label+'-apply',['iam','put-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime','--policy-document',self.file(label+'-policy.json',policy)],write=True)
        after=self.aws(label+'-readback',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(after==policy,'POLICY_READBACK_MISMATCH_'+label)

    def simulate(self,label,pins):
        for role,(arn,version) in pins.items():
            self.simulate_one(label+'-'+role,arn,version,'allowed')
        self.simulate_one(label+'-wrong-version',exact.PINS['load'][0],'00000000-0000-0000-0000-000000000000','implicitDeny')
        self.simulate_one(label+'-unrelated',exact.PREFIX+'unrelated-ABC123',exact.PINS['load'][1],'implicitDeny')

    def simulate_one(self,label,arn,version,decision):
        context=[{'ContextKeyName':k,'ContextKeyValues':[v],'ContextKeyType':'string'} for k,v in [('aws:RequestedRegion',REGION),('secretsmanager:VersionId',version),('secretsmanager:VersionStage','AWSCURRENT')]]
        request={'PolicySourceArn':f'arn:aws:iam::{ACCOUNT}:role/{ROLE}','ActionNames':['secretsmanager:GetSecretValue'],'ResourceArns':[arn],'ContextEntries':context}
        result=self.aws('simulate-'+label,['iam','simulate-principal-policy','--cli-input-json',self.file('simulate-'+label+'-input.json',request)])
        require(result['EvaluationResults'][0]['EvalDecision']==decision,'SIMULATION_MISMATCH_'+label)

    def upload_exact(self,current):
        try:
            self.aws('update-helper-exact',['lambda','update-function-code','--function-name',FUNCTION,'--zip-file','fileb://'+(PACKAGE/'lambda-rds-admin-exact-staged.zip').as_posix(),
                '--revision-id',current['RevisionId'],'--query',CREATE_QUERY],write=True)
        except Exception:
            self.save('helper-after-uncertain-upload.json',self.function(FUNCTION)); raise
        updated=self.wait_function(FUNCTION); self.check_helper(updated,CODE); self.ownership()
        self.save('helper-exact-active.json',updated)

    def invoke_exact(self,event,expected):
        operation=event['operation']; path=self.out/(operation+'-response.json')
        require(not path.exists(),'INVOKE_RESPONSE_EXISTS_NO_RETRY')
        self.save(operation+'-submitted.json',{'operation':operation,'noAutomaticRetry':True},exclusive=True)
        meta=self.aws('invoke-'+operation,['lambda','invoke','--function-name',FUNCTION,'--invocation-type','RequestResponse','--cli-binary-format','raw-in-base64-out',
            '--payload',self.file(operation+'-event.json',event),path.as_posix()],write=True)
        require(meta.get('StatusCode')==200 and not meta.get('FunctionError'),'FUNCTION_INVOCATION_FAILED_'+operation)
        result=load(path)
        require(result.get('status')==expected,'HELPER_STOPPED_'+str(result.get('stage','UNKNOWN')))
        require(result['initializationId']==self.id and result.get('recoveryBaselineSha256')==event['inspectionSha256'],'HELPER_RESULT_IDENTITY_MISMATCH')
        return result

    def run(self):
        self.phase='bootstrap'; current=self.bootstrap()
        phase_a=self.phase_a_policy()
        self.phase='exact-policy-A'; self.apply_policy('exact-existing',phase_a,self.phase_a_before()); self.simulate('phase-A',exact.PINS)
        self.phase='helper-upload'; self.upload_exact(current)
        self.phase='stageQuerySecret'; staged=self.invoke_exact(load(REVIEW/'stage-query.REVIEW.event.json'),'QUERY_CREATED_AWAITING_EXACT_AUTHORIZATION')
        query_arn=staged['queryCreatedArn']; query_version=staged['queryCreatedVersionId']
        self.phase='query-administrator-checkpoint'; self.secret_metadata('query',query_arn,query_version)
        versions=self.aws('query-versions',['secretsmanager','list-secret-version-ids','--secret-id',query_arn,'--include-deprecated'])
        require(len(versions['Versions'])==1 and versions['Versions'][0]['VersionId']==query_version and versions['Versions'][0]['VersionStages']==['AWSCURRENT'],'QUERY_VERSION_LIST_MISMATCH')
        phase_b,inspect,resume=exact.from_receipt(self.out/'stageQuerySecret-response.json')
        self.save('runtime-policy-exact-three.REVIEW.json',phase_b)
        self.save('query-authorization-checkpoint.json',{'queryArn':query_arn,'queryVersion':query_version,'creationResponseSha256':digest(self.out/'stageQuerySecret-response.json'),'valuesNotRetrievedByAdministrator':True})
        self.phase='exact-policy-B'; self.apply_policy('exact-three',phase_b,phase_a)
        pins=dict(exact.PINS,query=(query_arn,query_version)); self.simulate('phase-B',pins)
        require(not any('secretsmanager:CreateSecret' in s['Action'] for s in phase_b['Statement']),'CREATION_PERMISSION_RETAINED')
        require(self.endpoint()==load(REVIEW/'endpoint-with-temporary.REVIEW.json'),'ENDPOINT_DRIFT_BEFORE_RESUME')
        self.phase='inspectExactRecovery'; self.invoke_exact(inspect,'EXACT_RECOVERY_READY')
        self.phase='resumeExactRecovery'; result=self.invoke_exact(resume,'EXACT_RECOVERED')
        require(result['stage']=='COMPLETE' and result['applicationSecretArns']=={r:p[0] for r,p in pins.items()}
            and result['pinnedSecretVersions']=={r:p[1] for r,p in pins.items()} and result['createdSecretArns']=={},'EXACT_ACCEPTANCE_MISMATCH')
        self.save('exact-recovery-complete.json',{'status':'PASSED','responseSha256':digest(self.out/'resumeExactRecovery-response.json'),
            'queryCreationReceiptSha256':digest(self.out/'stageQuerySecret-response.json')})
        self.initialization_result()
        self.phase='bind'; self.bind()
        self.phase='deploy'; self.deploy()
        self.phase='test'; before=self.actual_configuration('before'); self.test(); after=self.actual_configuration('after')
        require(before['functions']==after['functions'] and before['database']==after['database'],'ROUND_CONFIGURATION_DRIFT')
        run_dir=Path(load(self.out/'test-complete.json')['runDirectory']); run_id=load(run_dir/'run.json')['runId']
        configuration={'runId':run_id,'capturedBeforeUtc':before['utc'],'capturedAfterUtc':after['utc'],'clientConcurrency':1,
            'functions':{k:{'before':before['functions'][k],'after':after['functions'][k]} for k in before['functions']},'database':{'before':before['database'],'after':after['database']}}
        self.save('actual-runtime-config.json',configuration)
        from export_timing_comparison import export
        self.save('timing-comparison.json',export(run_dir,self.out/'actual-runtime-config.json'))
        self.phase='cleanup'
        using=self.aws('helper-role-users',['lambda','list-functions','--query',"Functions[?Role=='arn:aws:iam::"+ACCOUNT+":role/"+ROLE+"'].FunctionName"])
        require(using==[FUNCTION],'UNEXPECTED_HELPER_ROLE_USER')
        self.check_helper(self.function(FUNCTION),CODE)
        live=self.aws('helper-final-policy',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(live==phase_b,'HELPER_POLICY_DRIFT_BEFORE_CLEANUP')
        self.cleanup()
        self.save('exact-release-complete.json',{'status':'PASSED','one1KOnly':True,'allRawTimingRecordsPreserved':True})

    def phase_a_policy(self): return load(REVIEW/'runtime-policy-exact-existing.REVIEW.json')
    def phase_a_before(self): return load(REVIEW/'runtime-policy-recovery.REVIEW.json')

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--directory',required=True); args=p.parse_args()
    path=Path(args.directory); require(not path.exists(),'NEW_EVIDENCE_DIRECTORY_REQUIRED')
    release=ExactRelease(path)
    try: release.run()
    except Exception as failure:
        release.save('STOP.json',{'phase':getattr(release,'phase','local'),'error':str(failure),'automaticRetry':False,'automaticRollbackOrCleanup':False,'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print('STOPPED: '+str(failure),flush=True); return 1
    return 0

if __name__=='__main__': sys.exit(main())
