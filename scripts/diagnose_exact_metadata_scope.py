"""Read-only DescribeSecret scope simulation and one later history query; no live metadata probe as helper."""
import datetime
import json
from pathlib import Path
import diagnose_secret_readback as diag
import prepare_exact_secret_policy as exact
from reconcile_exact_stage_stop import events

ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'test-output'/('exact-metadata-scope-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')); out.mkdir(); diag.OUT=out
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin': raise SystemExit('Wrong identity')
    resources=[exact.PINS['prepare'][0],exact.PINS['load'][0],exact.PREFIX+'tcss562-sync/rds-v1/prepare',exact.PREFIX+'tcss562-sync/rds-v1/load',
        exact.PREFIX+'tcss562-sync/rds-v1/query',exact.PREFIX+'tcss562-sync/rds-v1/query-??????']
    request={'PolicySourceArn':'arn:aws:iam::803964124311:role/'+diag.ROLE,'ActionNames':['secretsmanager:DescribeSecret'],'ResourceArns':resources,
        'ContextEntries':[{'ContextKeyName':'aws:RequestedRegion','ContextKeyValues':['us-east-2'],'ContextKeyType':'string'}]}
    path=out/'simulation-input.json'; path.write_text(json.dumps(request))
    diag.read('describe-scope-simulation',['iam','simulate-principal-policy','--cli-input-json','file://'+str(path)])
    diag.read('describe-history',['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue=DescribeSecret',
        '--start-time','2026-11-27T04:04:00Z','--end-time','2026-11-27T04:08:00Z'],events)
    print(out)

if __name__=='__main__': main()
