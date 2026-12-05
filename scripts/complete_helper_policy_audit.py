"""Finish read-only KMS and organization metadata audit with resolved key ARN."""
import concurrent.futures
import json
from pathlib import Path
import diagnose_secret_readback as diag

ROOT=Path(__file__).resolve().parents[1]
def main():
    folder=ROOT/'test-output/helper-effective-permissions-20261127T031228Z'; diag.OUT=folder
    key=json.loads((folder/'kms-key.json').read_text())['KeyMetadata']['Arn']
    identity=diag.read('followup-identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin': raise SystemExit('Wrong identity')
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        results=[pool.submit(diag.read,'kms-policy-resolved',['kms','get-key-policy','--key-id',key,'--policy-name','default']),
            pool.submit(diag.read,'organization',['organizations','describe-organization'])]
        for f in results: f.result()

if __name__=='__main__': main()
