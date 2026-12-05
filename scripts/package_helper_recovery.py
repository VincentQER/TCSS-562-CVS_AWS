"""Assemble an immutable local recovery release; no AWS operations."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'test-output/rds-admin-helper-recovery-final-20261127'

def main():
    OUT.mkdir(exist_ok=False)
    package = OUT / 'package'; package.mkdir()
    jar = package / 'rds-admin-recovery.jar'
    shutil.copy2(ROOT / 'target/client-sync-tlq.jar', jar)
    trust = package / 'rds-truststore.p12'
    shutil.copy2(ROOT / 'test-output/rds-admin-helper-null-metadata-20261126/package/rds-truststore.p12',trust)
    archive = package / 'lambda-rds-admin-recovery.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
        z.write(jar,'lib/rds-admin-recovery.jar'); z.write(trust,'rds-truststore.p12')
    reports = OUT / 'junit'; reports.mkdir()
    totals = dict.fromkeys(['tests','failures','errors','skipped'],0)
    for path in (ROOT / 'target/surefire-reports').glob('TEST-*.xml'):
        root = ET.parse(path).getroot()
        for key in totals: totals[key] += int(root.attrib[key])
        shutil.copy2(path,reports/path.name)
    assert totals['failures']==totals['errors']==totals['skipped']==0
    source = OUT / 'source-snapshot'; source.mkdir()
    paths = [ROOT/'pom.xml', *list((ROOT/'src/main').rglob('*')), ROOT/'src/test/java/edu/uw/tcss562/tlq/RdsAdminRecoveryTest.java', ROOT/'src/test/java/edu/uw/tcss562/tlq/RdsAdminOnceHandlerTest.java']
    hashes = {}
    for path in paths:
        if path.is_file():
            relative = path.relative_to(ROOT); dest = source/relative; dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(path,dest); hashes[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = {p.name:{'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':p.stat().st_size} for p in package.iterdir()}
    manifest[archive.name]['codeSha256'] = base64.b64encode(hashlib.sha256(archive.read_bytes()).digest()).decode()
    (package/'sha256-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    evidence = {'status':'LOCAL_BUILD_TESTS_PASSED_NOT_DEPLOYED','javaTests':totals,'sourceSha256':hashes,'awsInvocations':0,
        'permissionRepairEvidence':'test-output/helper-tag-repair-20261127T014025Z/result.json',
        'cloudHelperStillUsesOldPackage':True,'recoveryInvoked':False}
    (OUT/'package-provenance.json').write_text(json.dumps(evidence,indent=2)+'\n')
    event={'operation':'recoveryInspect','initializationId':'0491946a-c634-4582-beea-20abdbbe6299',
        'prepareSecretArn':'arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/prepare-MiGVgc',
        'prepareVersionId':'ef9ad278-9898-36bb-8b7c-6bf91bf45470',
        'inspectionSha256':'80fd8f4496e9b9c078092b8836f17106b6d0d2db84b2fc1eb571df62a816de7e'}
    review=ROOT/'deployment/rds-mysql-alignment/admin-helper'
    (review/'recovery-inspect.REVIEW.event.json').write_text(json.dumps(event,indent=2)+'\n')
    event.update(operation='recover',approvedCharset='utf8mb4',approvedCollation='utf8mb4_0900_ai_ci',acknowledgeDdlAutoCommit=True,acknowledgeNoAutomaticRetry=True)
    (review/'recover.REVIEW.event.json').write_text(json.dumps(event,indent=2)+'\n')
    print(json.dumps({'package':manifest,'tests':totals},indent=2))

if __name__=='__main__': main()
