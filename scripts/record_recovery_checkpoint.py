"""Record local recovery acceptance and the already completed narrow IAM action."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-admin-helper-recovery-final-20261127'
summary='''## Helper IAM repair applied; independent recovery release ready for review - 2026-11-27 UTC

Authorized single-key repair completed using verified account803964124311/user/tcss562-admin in us-east-2. Exact role ID/tags, original policy and approved SHA checked; one PutRolePolicy accepted and readback matched. Only ReadOnlyThisAttemptAppSecrets tag key changed to aws:ResourceTag/InitializationId. No endpoint/business role update or Secret-value read. Evidence: test-output/helper-tag-repair-20261127T014025Z.

Independent recoveryInspect/recover operations implemented with fixed Prepare ARN/version/owner, approved baseline/TLS checks, lock and absence rechecks, pinned in-memory reads, reuse of existing Prepare credential, creation/readback of only missing Load/Query Secrets, unchanged canonical SQL and exact grants. Unexpected objects/version drift/uncertain requests stop without replay. Original initialize and STOP remain untouched. Distinct response fields identify reused versus created Secret ARNs.

Final release test-output/rds-admin-helper-recovery-final-20261127/package: ZIP SHA256 be7ad19b0b515d239f3d5d5baf2fb38a3af5ef9b32270d0c6aeae9994e09ceca; AWS Base64 vnrRmwtRXSOfPV1bry+zijr175syJw0MaurpmU4Jzso=; JAR SHA256 2f21431928cb02069eb6d7bc7e8f2b34f49f911e181063066c329337097065e6. Java138 tests and packaged pre-network/JDBC/SDK smoke passed; Python exporter3/independent verifier5 passed; local reference998/14493.04/all1-36-1 passed. Production source changed only RdsAdminOnceHandler relative to the preceding helper release. Old application deployment package and helper releases retained.

Cloud still runs previous helper code; recovery package NOT uploaded, no recovery invocation/SQL initialization/business deployment/Prepare/1K/cleanup. See admin-helper/secret-recovery.REVIEW.md (under rds-mysql-alignment from deployment/) for exact approval sequence. The old release controller still expects original initialize acceptance: do not reset STOP or manufacture initialize-response files. Separate recovery receipt integration must be reviewed before downstream operations. Await consolidated confirmation before cloud recovery.

Timing remains custom handler metadata plus timing.jsonl, NOT SAAF, no new timing table. File-only comparison exporter supports processing/handoff statistics, missing/negative counts and configuration evidence. Same-round actual memory/concurrency still needs before/after cloud readbacks at the authorized test checkpoint. Teammate5M files were not accessible; detailed SAAF boundary/memory assertions remain unverified. No larger run added; target remains one real RDS1K after accepted recovery.

'''
for relative in ['deployment/HANDOFF.md','deployment/PROGRESS.md','deployment/rds-mysql-alignment/IMPLEMENTATION.md']:
    path=ROOT/relative; text=path.read_text(encoding='utf-8-sig'); header,body=text.split('\n',1)
    path.write_text(header+'\n\n'+summary+body.lstrip('\n'),encoding='utf-8')
shutil.copy2(ROOT/'test-output/rds-admin-helper-recovery-20261127/RecoveryPackageSmoke.java',OUT/'RecoveryPackageSmoke.java')
smoke=subprocess.run(['java','-cp',str(OUT/'package/rds-admin-recovery.jar'),str(OUT/'RecoveryPackageSmoke.java')],capture_output=True,text=True)
(OUT/'packaged-smoke.log').write_text(smoke.stdout+smoke.stderr)
assert smoke.returncode==0
for name in ['export_timing_comparison.py','tests/test_export_timing_comparison.py','package_helper_recovery.py','apply_helper_tag_repair.py']:
    dest=OUT/'source-snapshot/scripts'/name; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(ROOT/'scripts'/name,dest)
result={'status':'LOCAL_RECOVERY_READY_CLOUD_RECOVERY_NOT_RUN','javaTests':138,'pythonExporterTests':3,'pythonIndependentVerifierTests':5,'packagedSmoke':'PASSED','referenceCorrectness':'998/14493.04/groups1-36-1','actualRdsCorrectness':'NOT_RUN','timingSamples':0,'permissionRepair':'APPLIED_AND_READBACK_MATCHED','helperUpload':'NOT_RUN','recoveryInvoke':'NOT_RUN'}
(OUT/'checkpoint-result.json').write_text(json.dumps(result,indent=2)+'\n')
(OUT/'evidence-sha256.json').write_text(json.dumps({p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.rglob('*') if p.is_file() and p.name!='evidence-sha256.json'},indent=2)+'\n')
print(json.dumps(result,indent=2))
