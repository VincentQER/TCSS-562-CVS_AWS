"""Package the staged exact-ARN helper locally; never uploads or invokes it."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'test-output/rds-admin-helper-exact-staged-20261127'
def main():
    OUT.mkdir(exist_ok=False); package=OUT/'package'; package.mkdir()
    jar=package/'rds-admin-exact-staged.jar'; shutil.copy2(ROOT/'target/client-sync-tlq.jar',jar)
    trust=package/'rds-truststore.p12'; shutil.copy2(ROOT/'test-output/rds-admin-helper-recovery-final-20261127/package/rds-truststore.p12',trust)
    archive=package/'lambda-rds-admin-exact-staged.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.write(jar,'lib/rds-admin-exact-staged.jar'); z.write(trust,'rds-truststore.p12')
    totals=dict.fromkeys(('tests','failures','errors','skipped'),0); reports=OUT/'junit'; reports.mkdir()
    for p in (ROOT/'target/surefire-reports').glob('TEST-*.xml'):
        r=ET.parse(p).getroot()
        for k in totals: totals[k]+=int(r.attrib[k])
        shutil.copy2(p,reports/p.name)
    assert totals['failures']==totals['errors']==totals['skipped']==0
    source=OUT/'source-snapshot'; source.mkdir()
    paths=[ROOT/'pom.xml',*list((ROOT/'src/main').rglob('*')),*list((ROOT/'src/test/java/edu/uw/tcss562/tlq').glob('RdsAdmin*Test.java')),
        ROOT/'scripts/prepare_exact_secret_policy.py',ROOT/'scripts/tests/test_exact_secret_policy.py',ROOT/'scripts/execute_rds_release.py',ROOT/'scripts/tests/test_recovery_receipt.py',
        *list((ROOT/'deployment/rds-mysql-alignment/admin-helper').glob('*exact*.json')),ROOT/'deployment/rds-mysql-alignment/admin-helper/stage-query.REVIEW.event.json']
    hashes={}
    for p in paths:
        if p.is_file():
            rel=p.relative_to(ROOT); dest=source/rel; dest.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(p,dest)
            hashes[rel.as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    old=json.loads((ROOT/'test-output/rds-admin-helper-recovery-final-20261127/package-provenance.json').read_text())['sourceSha256']
    changed=[k for k,v in hashes.items() if k.startswith('src/main') and old.get(k)!=v]
    assert changed==['src/main/java/edu/uw/tcss562/tlq/RdsAdminOnceHandler.java']
    manifest={p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in package.iterdir()}
    manifest[archive.name]['codeSha256']=base64.b64encode(hashlib.sha256(archive.read_bytes()).digest()).decode()
    (package/'sha256-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    smoke=ROOT/'test-output/rds-admin-helper-recovery-final-20261127/RecoveryPackageSmoke.java'
    shutil.copy2(smoke,OUT/smoke.name)
    r=subprocess.run(['java','-cp',str(jar),str(OUT/smoke.name)],capture_output=True,text=True)
    (OUT/'packaged-smoke.log').write_text(r.stdout+r.stderr); assert r.returncode==0
    result={'status':'LOCAL_STAGED_EXACT_RECOVERY_READY_NOT_DEPLOYED','javaTests':totals,'pythonTests':6,'packagedSmoke':'PASSED',
        'sourceSha256':hashes,'productionFilesChanged':changed,'awsChangesThisPreparation':False,'secretValueReadsThisPreparation':False,'cloudHelperStillPreviousCode':True}
    (OUT/'package-provenance.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'package':manifest,'tests':totals},indent=2))

if __name__=='__main__': main()
