"""Authorized Description refresh, ONE exact inspection, first DDL, deployment and ONE 1K."""
import argparse
import datetime
from pathlib import Path
import shutil
import sys
from execute_exact_rds_recovery import ExactRelease, ROOT, REVIEW, ORIGINAL, FUNCTION, ROLE, CODE, digest, load, require
import prepare_exact_secret_policy as exact

PREVIOUS=ROOT/'test-output/rds-metadata-continuation-20261127-01'
RECEIPT_SHA='5fc5133edbcde6de12aee0716b61ff7af9c097813772c5de14e4b5e061f2182d'

class RefreshedRecovery(ExactRelease):
    def bootstrap_existing_three(self):
        self.packages()
        require(not (ROOT/'.local-round.lock').exists(),'UNRESOLVED_ROUND_LOCK')
        require(digest(PREVIOUS/'stageQuerySecret-response.json')==RECEIPT_SHA,'QUERY_CREATION_RECEIPT_DRIFT')
        prior=load(PREVIOUS/'inspectExactRecovery-response.json')
        require(prior['status']=='STOPPED' and prior['stage']=='EXACT_READ_PINNED_QUERY'
            and prior['writesMayHaveCommitted'] is False and prior['ddlMayHaveCommitted'] is False,'UNRECONCILED_PREVIOUS_STOP')
        phase_b,inspect,resume=exact.from_receipt(PREVIOUS/'stageQuerySecret-response.json')
        require(phase_b==load(PREVIOUS/'exact-three-policy.json'),'FROZEN_PHASE_B_DRIFT')
        self.identity('tcss562-admin','tcss562-admin'); self.identity('tcss562-dev','tlq-dev')
        self.database('target-before-helper-refresh'); owner=self.ownership()
        require('PermissionsBoundary' not in owner,'UNEXPECTED_ROLE_BOUNDARY')
        names=self.aws('helper-inline-names',['iam','list-role-policies','--role-name',ROLE])
        attached=self.aws('helper-attached',['iam','list-attached-role-policies','--role-name',ROLE])
        require(names['PolicyNames']==['RdsAdminOnceRuntime'] and not attached['AttachedPolicies'],'HELPER_POLICY_SET_DRIFT')
        live=self.aws('helper-policy-before-refresh',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(live==phase_b,'EXACT_POLICY_DRIFT_NO_UPDATE_ALLOWED')
        require(self.endpoint()==load(REVIEW/'endpoint-with-temporary.REVIEW.json'),'ENDPOINT_DRIFT')
        pins={role:(arn,prior['pinnedSecretVersions'][role]) for role,arn in prior['applicationSecretArns'].items()}
        for role,(arn,version) in pins.items(): self.secret_metadata(role,arn,version)
        current=self.function(FUNCTION); self.check_helper(current,CODE)
        require(self.aws('helper-concurrency',['lambda','get-function-concurrency','--function-name',FUNCTION]).get('ReservedConcurrentExecutions')==1,'HELPER_CONCURRENCY_DRIFT')
        before=load(ORIGINAL/'functions-before.json')
        for suffix,old in before.items(): require(self.function('tcss562-sync-'+suffix)==old,'BUSINESS_FUNCTION_DRIFT')
        for name in ('functions-before.json','creation-receipt.json'): shutil.copy2(ORIGINAL/name,self.out/name)
        shutil.copy2(PREVIOUS/'stageQuerySecret-response.json',self.out/'stageQuerySecret-response.json')
        self.save('existing-three-lineage.json',{'priorDirectory':str(PREVIOUS),'priorStopSha256':digest(PREVIOUS/'STOP.json'),
            'queryCreationReceiptSha256':RECEIPT_SHA,'queryCreatedThisRun':False,'allOriginalStopsPreserved':True,'rolePolicyUnchanged':True})
        return current,phase_b,pins,inspect,resume

    def refresh_helper_description(self,current,phase_b):
        reviewed=load(REVIEW/'helper-execution-refresh.REVIEW.json')
        meta=self.aws('helper-description-before',['lambda','get-function-configuration','--function-name',FUNCTION,
            '--query','{Description:Description,RevisionId:RevisionId,CodeSha256:CodeSha256,LastModified:LastModified}'])
        require(meta['RevisionId']==current['RevisionId'] and meta['CodeSha256']==CODE,'HELPER_DRIFT_BEFORE_REFRESH')
        require(meta.get('Description','')==reviewed['beforeImage'].get('Description',''),'DESCRIPTION_BEFORE_IMAGE_MISMATCH')
        request=dict(reviewed['request'],RevisionId=current['RevisionId'])
        require(set(request)=={'FunctionName','RevisionId','Description'} and request['FunctionName']==FUNCTION,'REFRESH_SCOPE_MISMATCH')
        require(request['Description']!=meta.get('Description',''),'REFRESH_MUST_BE_A_REAL_CHANGE')
        self.save('helper-operational-before.json',current)
        try:
            self.aws('refresh-helper-description',['lambda','update-function-configuration','--cli-input-json',self.file('refresh-helper-request.json',request),
                '--query','{FunctionName:FunctionName,RevisionId:RevisionId,CodeSha256:CodeSha256,State:State,LastUpdateStatus:LastUpdateStatus}'],write=True)
        except Exception:
            self.save('helper-after-uncertain-refresh.json',self.function(FUNCTION)); raise
        after=self.wait_function(FUNCTION); self.check_helper(after,CODE)
        require(after['RevisionId']!=current['RevisionId'],'REFRESH_REVISION_DID_NOT_CHANGE')
        for key in current:
            if key in ('RevisionId','EnvironmentNames','VpcConfig'): continue
            require(current[key]==after[key],'REFRESH_CHANGED_OPERATIONAL_FIELD_'+key)
        require(set(current['EnvironmentNames'])==set(after['EnvironmentNames']),'REFRESH_ENV_NAMES_CHANGED')
        normalize=lambda v:{k:sorted(value) if isinstance(value,list) else value for k,value in v.items()}
        require(normalize(current['VpcConfig'])==normalize(after['VpcConfig']),'REFRESH_VPC_CHANGED')
        updated=self.aws('helper-description-after',['lambda','get-function-configuration','--function-name',FUNCTION,
            '--query','{Description:Description,RevisionId:RevisionId,CodeSha256:CodeSha256,LastModified:LastModified}'])
        require(updated['Description']==request['Description'] and updated['RevisionId']==after['RevisionId'] and updated['CodeSha256']==CODE,'DESCRIPTION_REFRESH_ACCEPTANCE_FAILED')
        policy=self.aws('helper-policy-after-refresh',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(policy==phase_b,'REFRESH_POLICY_CHANGED')
        self.save('helper-refresh-complete.json',{'status':'PASSED','oldRevisionId':current['RevisionId'],'newRevisionId':after['RevisionId'],
            'lastModified':updated['LastModified'],'codeAndOperationalConfigurationUnchanged':True,'iamUnchanged':True,'onlyDescriptionChanged':True})

    def run(self):
        self.phase='bootstrap-existing-three'; current,phase_b,pins,inspect,resume=self.bootstrap_existing_three()
        self.phase='refresh-helper-description'; self.refresh_helper_description(current,phase_b)
        self.phase='inspectExactRecovery'; ready=self.invoke_exact(inspect,'EXACT_RECOVERY_READY')
        require(ready['applicationSecretArns']=={r:p[0] for r,p in pins.items()} and ready['pinnedSecretVersions']=={r:p[1] for r,p in pins.items()}
            and ready['writesMayHaveCommitted'] is False and ready['ddlMayHaveCommitted'] is False,'INSPECT_PIN_OR_WRITE_MISMATCH')
        self.save('inspect-exact-accepted.json',{'status':'PASSED','responseSha256':digest(self.out/'inspectExactRecovery-response.json')})
        self.phase='resumeExactRecovery'; result=self.invoke_exact(resume,'EXACT_RECOVERED')
        require(result['stage']=='COMPLETE' and result['applicationSecretArns']=={r:p[0] for r,p in pins.items()}
            and result['pinnedSecretVersions']=={r:p[1] for r,p in pins.items()} and result['createdSecretArns']=={},'EXACT_ACCEPTANCE_MISMATCH')
        self.save('exact-recovery-complete.json',{'status':'PASSED','responseSha256':digest(self.out/'resumeExactRecovery-response.json'),
            'queryCreationReceiptSha256':RECEIPT_SHA})
        self.initialization_result()
        self.phase='bind'; self.bind()
        # These approved code/config updates refresh each application after its execution-role grant.
        # No application handler is invoked between role updates and deployment acceptance.
        self.phase='deploy-and-refresh-application-environments'; self.deploy()
        self.save('application-refresh-order.json',{'status':'PASSED','executionRoleGrantsPrecededCodeAndConfigUpdates':True,
            'noBusinessInvocationBeforeRefresh':True,'functions':['prepare-round','load','query'],'transformCodeAlsoDeployed':True})
        self.phase='test'; before=self.actual_configuration('before'); self.test(); after=self.actual_configuration('after')
        require(before['functions']==after['functions'] and before['database']==after['database'],'ROUND_CONFIGURATION_DRIFT')
        run_dir=Path(load(self.out/'test-complete.json')['runDirectory']); run_id=load(run_dir/'run.json')['runId']
        configuration={'runId':run_id,'capturedBeforeUtc':before['utc'],'capturedAfterUtc':after['utc'],'clientConcurrency':1,
            'functions':{k:{'before':before['functions'][k],'after':after['functions'][k]} for k in before['functions']},'database':{'before':before['database'],'after':after['database']}}
        self.save('actual-runtime-config.json',configuration)
        from export_timing_comparison import export
        self.save('timing-comparison.json',export(run_dir,self.out/'actual-runtime-config.json'))
        self.phase='cleanup'
        using=self.aws('helper-role-users',['lambda','list-functions','--query',"Functions[?Role=='arn:aws:iam::803964124311:role/"+ROLE+"'].FunctionName"])
        require(using==[FUNCTION],'UNEXPECTED_HELPER_ROLE_USER')
        self.check_helper(self.function(FUNCTION),CODE)
        live=self.aws('helper-final-policy',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(live==phase_b,'HELPER_POLICY_DRIFT_BEFORE_CLEANUP')
        self.cleanup()
        self.save('refreshed-release-complete.json',{'status':'PASSED','one1KOnly':True,'allTimingRecordsPreserved':True})

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--directory',required=True); args=p.parse_args()
    path=Path(args.directory); require(not path.exists(),'NEW_EVIDENCE_DIRECTORY_REQUIRED'); release=RefreshedRecovery(path)
    try: release.run()
    except Exception as failure:
        release.save('STOP.json',{'phase':getattr(release,'phase','local'),'error':str(failure),'automaticRetry':False,'automaticRollbackOrCleanup':False,
            'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print('STOPPED: '+str(failure),flush=True); return 1
    return 0

if __name__=='__main__': sys.exit(main())
