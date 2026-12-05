"""Prepared continuation ONLY after explicit approval of metadata repair and one extra stage invocation."""
import argparse
import datetime
from pathlib import Path
import shutil
import sys
from execute_exact_rds_recovery import ExactRelease, ROOT, REVIEW, ORIGINAL, FUNCTION, ROLE, CODE, digest, load, require
import prepare_exact_secret_policy as exact

STOPPED=ROOT/'test-output/rds-exact-execution-20261127-01'

class MetadataContinuation(ExactRelease):
    def phase_a_policy(self):
        path=REVIEW/'runtime-policy-exact-query-metadata.REVIEW.json'
        require(digest(path)=='e90f28f38047d3191af4fb4b9ff7d256140159f9cdd26406463c4fde98138159','METADATA_REPAIR_REVIEW_DRIFT')
        return load(path)
    def phase_a_before(self): return load(REVIEW/'runtime-policy-exact-existing.REVIEW.json')
    def bootstrap(self):
        self.packages(); self.phase_a_policy()
        prior=load(STOPPED/'stageQuerySecret-response.json')
        require(load(STOPPED/'STOP.json')['phase']=='stageQuerySecret' and prior['status']=='STOPPED'
            and prior['stage']=='EXACT_INSPECT_GUARDS' and prior['writesMayHaveCommitted'] is False
            and prior['ddlMayHaveCommitted'] is False and prior['attemptedSecretNames']==[],'PRIOR_STOP_NOT_SAFE_FOR_THIS_CONTINUATION')
        require(not (ROOT/'.local-round.lock').exists(),'UNRESOLVED_ROUND_LOCK')
        self.identity('tcss562-admin','tcss562-admin'); self.identity('tcss562-dev','tlq-dev')
        self.database('target-before-metadata-continuation'); owner=self.ownership()
        require('PermissionsBoundary' not in owner,'UNEXPECTED_ROLE_BOUNDARY')
        names=self.aws('helper-inline-names',['iam','list-role-policies','--role-name',ROLE])
        attached=self.aws('helper-attached',['iam','list-attached-role-policies','--role-name',ROLE])
        require(names['PolicyNames']==['RdsAdminOnceRuntime'] and not attached['AttachedPolicies'],'HELPER_POLICY_SET_DRIFT')
        policy=self.aws('metadata-repair-before',['iam','get-role-policy','--role-name',ROLE,'--policy-name','RdsAdminOnceRuntime'])['PolicyDocument']
        require(policy==self.phase_a_before(),'POLICY_BEFORE_IMAGE_MISMATCH')
        require(self.endpoint()==load(REVIEW/'endpoint-with-temporary.REVIEW.json'),'ENDPOINT_DRIFT')
        current=self.function(FUNCTION); self.check_helper(current,CODE)
        require(current['RevisionId']=='0ed3476c-d39c-4913-9dda-5431717c68ae','HELPER_REVISION_DRIFT')
        self.save('helper-before.json',current)
        require(self.aws('helper-concurrency',['lambda','get-function-concurrency','--function-name',FUNCTION]).get('ReservedConcurrentExecutions')==1,'HELPER_CONCURRENCY_DRIFT')
        for role,(arn,version) in exact.PINS.items(): self.secret_metadata(role,arn,version)
        absent=self.aws('query-absence',['secretsmanager','describe-secret','--secret-id','tcss562-sync/rds-v1/query'],absent=('ResourceNotFoundException',))
        require(absent is None,'QUERY_EXISTS_STOP_NO_REPLAY')
        for suffix,old in load(ORIGINAL/'functions-before.json').items():
            require(self.function('tcss562-sync-'+suffix)==old,'BUSINESS_FUNCTION_DRIFT')
        for name in ('functions-before.json','creation-receipt.json'): shutil.copy2(ORIGINAL/name,self.out/name)
        self.save('metadata-continuation-lineage.json',{'priorDirectory':str(STOPPED),'priorStopSha256':digest(STOPPED/'STOP.json'),
            'priorResponseSha256':digest(STOPPED/'stageQuerySecret-response.json'),'additionalStageInvocation':True,'helperReupload':False,'originalStopsPreserved':True})
        return current
    def upload_exact(self,current):
        self.phase='helper-reuse-no-upload'
        fresh=self.function(FUNCTION); self.check_helper(fresh,CODE)
        require(fresh['RevisionId']==current['RevisionId'],'HELPER_REVISION_DRIFT_AFTER_POLICY_REPAIR')
        self.save('helper-reused-no-upload.json',fresh)

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--directory',required=True); args=p.parse_args()
    path=Path(args.directory); require(not path.exists(),'NEW_EVIDENCE_DIRECTORY_REQUIRED'); release=MetadataContinuation(path)
    try: release.run()
    except Exception as error:
        release.save('STOP.json',{'phase':getattr(release,'phase','local'),'error':str(error),'automaticRetry':False,'automaticRollbackOrCleanup':False,
            'time':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print('STOPPED: '+str(error),flush=True); return 1
    return 0

if __name__=='__main__': sys.exit(main())
