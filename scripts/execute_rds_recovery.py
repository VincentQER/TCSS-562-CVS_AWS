"""Authorized single recovery lineage, deployment and ONE 1K. No write retries."""
import argparse
import datetime
import json
from pathlib import Path
import shutil
import sys
from execute_rds_release import Release, ROOT, REVIEW, APP, FUNCTION, ROLE, REGION, ACCOUNT, CONFIG_QUERY, CREATE_QUERY, digest, load, require

PACKAGE=ROOT/'test-output/rds-admin-helper-recovery-final-20261127/package'
PREVIOUS=ROOT/'test-output/rds-resume-20261127T002052Z'
ZIP_SHA='be7ad19b0b515d239f3d5d5baf2fb38a3af5ef9b32270d0c6aeae9994e09ceca'
CODE_SHA='vnrRmwtRXSOfPV1bry+zijr175syJw0MaurpmU4Jzso='
OLD_CODE='zsTkC18VBhnXw6FaZwKyw5oiCf5rVgyIxP9Ewf73FTo='
PREPARE='arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/prepare-MiGVgc'
VERSION='ef9ad278-9898-36bb-8b7c-6bf91bf45470'

class Recovery(Release):
    def packages(self):
        require(digest(PACKAGE/'lambda-rds-admin-recovery.zip')==ZIP_SHA,'RECOVERY_ZIP_HASH_MISMATCH')
        require(digest(PACKAGE/'rds-admin-recovery.jar')=='2f21431928cb02069eb6d7bc7e8f2b34f49f911e181063066c329337097065e6','RECOVERY_JAR_HASH_MISMATCH')
        for name,expected in {'lambda-rds-gp3.zip':'9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a','client-sync-tlq-rds-gp3.jar':'0cf418ac31ebb90b1f4031e5889174499410445cdb8210bf9c93633e061f6bed'}.items():
            require(digest(APP/name)==expected,'APPLICATION_PACKAGE_HASH_MISMATCH')

    def ownership(self):
        role=super().ownership()
        require(role['RoleId']=='AROA3WL767SL56FR4VELB','ROLE_IMMUTABLE_ID_MISMATCH')
        require({t['Key']:t['Value'] for t in role['Tags']}==self.config['Tags'],'ROLE_TAG_MISMATCH')
        tags=self.aws('helper-project-tags',['lambda','list-tags','--resource',f'arn:aws:lambda:{REGION}:{ACCOUNT}:function:{FUNCTION}'])
        require(tags['Tags']==self.config['Tags'],'HELPER_TAG_MISMATCH')
        return role

    def check_helper(self,item,code):
        require(item['CodeSha256']==code and item['State']=='Active' and item['LastUpdateStatus']=='Successful','HELPER_CODE_STATE_MISMATCH')
        require(all(item[k]==self.config[k] for k in ['Handler','Role','Runtime','Architectures','MemorySize','Timeout']),'HELPER_CONFIG_MISMATCH')
        env=self.config['Environment']['Variables']
        require(set(item['EnvironmentNames'])==set(env) and all(item['SafeVariables'][k]==v for k,v in env.items()),'HELPER_ENV_MISMATCH')
        vpc=item['VpcConfig']; expected=self.config['VpcConfig']
        require(vpc['VpcId']=='vpc-064db30f86f55ef36' and set(vpc['SubnetIds'])==set(expected['SubnetIds']) and set(vpc['SecurityGroupIds'])==set(expected['SecurityGroupIds']),'HELPER_NETWORK_MISMATCH')

    def bootstrap(self):
        require(not (ROOT/'.local-round.lock').exists(),'UNRESOLVED_ROUND_LOCK')
        self.packages(); self.identity('tcss562-admin','tcss562-admin'); self.identity('tcss562-dev','tlq-dev')
        self.database('rds-before-recovery'); self.ownership()
        policy=self.aws('helper-policy',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])
        require(policy['PolicyDocument']==load(REVIEW/'runtime-policy-recovery.REVIEW.json'),'REPAIRED_POLICY_DRIFT')
        require(self.endpoint()==load(REVIEW/'endpoint-with-temporary.REVIEW.json'),'ENDPOINT_POLICY_DRIFT')
        current=self.function(FUNCTION); self.check_helper(current,OLD_CODE)
        self.save('helper-before.json',current)
        concurrent=self.aws('helper-concurrency',['lambda','get-function-concurrency','--function-name',FUNCTION])
        require(concurrent.get('ReservedConcurrentExecutions')==1,'HELPER_CONCURRENCY_MISMATCH')
        meta=self.aws('prepare-metadata',['secretsmanager','describe-secret','--secret-id',PREPARE])
        require(meta['ARN']==PREPARE and meta.get('VersionIdsToStages')=={VERSION:['AWSCURRENT']}
            and {t['Key']:t['Value'] for t in meta['Tags']}==self.config['Tags'] and not meta.get('DeletedDate') and not meta.get('RotationEnabled'),'PREPARE_SECRET_DRIFT')
        for suffix in ('load','query'):
            absent=self.aws('missing-secret-'+suffix,['secretsmanager','describe-secret','--secret-id','tcss562-sync/rds-v1/'+suffix],absent=('ResourceNotFoundException',))
            require(absent is None,'UNEXPECTED_APPLICATION_SECRET')
        baseline=load(PREVIOUS/'functions-before.json')
        for suffix,old in baseline.items():
            actual=self.function('tcss562-sync-'+suffix)
            require(actual==old,'BUSINESS_FUNCTION_DRIFT_BEFORE_RECOVERY')
        for name in ('functions-before.json','creation-receipt.json'):
            shutil.copy2(PREVIOUS/name,self.out/name)
        self.save('recovery-lineage.json',{'originalDirectory':str(PREVIOUS),'originalStopSha256':digest(PREVIOUS/'STOP.json'),'originalInitializeResponseSha256':digest(PREVIOUS/'initialize-response.json'),'newAuthorization':'User authorized reviewed recovery and downstream single 1K; original STOP preserved.'})
        self.save('provision-complete.json',{'status':'EXISTING_RESOURCES_OWNERSHIP_VERIFIED','notRecreated':True})
        return current

    def upload(self,current):
        try:
            self.aws('update-helper-recovery',['lambda','update-function-code','--function-name',FUNCTION,'--zip-file','fileb://'+(PACKAGE/'lambda-rds-admin-recovery.zip').as_posix(),'--revision-id',current['RevisionId'],'--query',CREATE_QUERY],write=True)
        except Exception:
            # One read-only reconciliation, never resubmit even if code now exists.
            self.save('helper-after-uncertain-upload.json',self.function(FUNCTION))
            raise
        updated=self.wait_function(FUNCTION); self.check_helper(updated,CODE_SHA); self.ownership()
        self.save('helper-recovery-active.json',updated)

    def invoke_recovery(self,operation):
        event=load(REVIEW/('recovery-inspect.REVIEW.event.json' if operation=='recoveryInspect' else 'recover.REVIEW.event.json'))
        target=self.out/(operation+'-response.json')
        require(not target.exists(),'RESPONSE_EXISTS_NO_REPLAY')
        payload=self.file(operation+'-event.json',event)
        meta=self.aws('invoke-'+operation,['lambda','invoke','--function-name',FUNCTION,'--invocation-type','RequestResponse','--cli-binary-format','raw-in-base64-out','--payload',payload,target.as_posix()],write=True)
        require(meta.get('StatusCode')==200 and not meta.get('FunctionError'),'HELPER_INVOKE_ERROR')
        result=load(target)
        expected='RECOVERY_READY' if operation=='recoveryInspect' else 'RECOVERED'
        require(result.get('status')==expected,'HELPER_STOPPED_'+str(result.get('stage','UNKNOWN')))
        require(result['initializationId']==self.id and result['reusedPrepareVersionId']==VERSION
            and result['reusedSecretArns']=={'prepare':PREPARE},'RECOVERY_PIN_MISMATCH')
        if operation=='recover':
            require(result['stage']=='COMPLETE' and set(result['createdSecretArns'])=={'load','query'}
                and result['applicationSecretArns']['prepare']==PREPARE,'RECOVERY_ACCEPTANCE_MISMATCH')
            self.save('recovery-complete.json',{'status':'PASSED','responseSha256':digest(target),'originalFailedInitializePreserved':True})
            self.initialization_result()
        return result

    def actual_configuration(self,label):
        config={}
        fields=['FunctionName','CodeSha256','RevisionId','MemorySize','Timeout','Runtime','Architectures','State','LastUpdateStatus']
        for suffix in ('transform','prepare-round','load','query'):
            item=self.function('tcss562-sync-'+suffix)
            saved={key:item[key] for key in fields}
            saved.update(self.aws(label+'-concurrency-'+suffix,['lambda','get-function-concurrency','--function-name',item['FunctionName']]))
            config[suffix]=saved
        db=self.database(label+'-rds-configuration')
        mapping={'Engine':'Engine','EngineVersion':'Version','DBInstanceClass':'Class','AllocatedStorage':'GiB','StorageType':'Storage','Iops':'Iops','StorageThroughput':'Throughput','MultiAZ':'MultiAZ','DBParameterGroups':'ParameterGroups','DBInstanceStatus':'Status'}
        database={k:db[v] for k,v in mapping.items()}; database['DBInstanceIdentifier']='tcss562-sync-rds-mysql'
        result={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'functions':config,'database':database}
        self.save('actual-configuration-'+label+'.json',result)
        return result

    def run(self):
        self.phase='bootstrap'; current=self.bootstrap()
        self.phase='upload'; self.upload(current)
        self.phase='recoveryInspect'; self.invoke_recovery('recoveryInspect')
        self.phase='recover'; self.invoke_recovery('recover')
        self.phase='bind'; self.bind()
        self.phase='deploy'; self.deploy()
        self.phase='test'; before=self.actual_configuration('before'); self.test()
        after=self.actual_configuration('after')
        require(before['functions']==after['functions'] and before['database']==after['database'],'ROUND_CONFIGURATION_DRIFT')
        run_dir=Path(load(self.out/'test-complete.json')['runDirectory'])
        run_id=load(run_dir/'run.json')['runId']
        configuration={'runId':run_id,'capturedBeforeUtc':before['utc'],'capturedAfterUtc':after['utc'],'clientConcurrency':1,
            'functions':{k:{'before':before['functions'][k],'after':after['functions'][k]} for k in before['functions']},
            'database':{'before':before['database'],'after':after['database']}}
        self.save('actual-runtime-config.json',configuration)
        from export_timing_comparison import export
        self.save('timing-comparison.json',export(run_dir,self.out/'actual-runtime-config.json'))
        self.phase='cleanup'; self.cleanup()
        self.save('recovery-release-complete.json',{'status':'PASSED','one1KOnly':True,'allTimingRecordsRetained':True})

def main():
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--directory',required=True)
    args=parser.parse_args(); path=Path(args.directory)
    require(not path.exists(),'NEW_EVIDENCE_DIRECTORY_REQUIRED')
    release=Recovery(path)
    try:
        release.run()
    except Exception as error:
        release.save('STOP.json',{'phase':getattr(release,'phase','LOCAL_VALIDATION'),'error':str(error),'automaticRetry':False,'automaticRollbackOrCleanup':False,'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print('STOPPED: '+str(error),flush=True)
        return 1
    return 0

if __name__=='__main__': sys.exit(main())
