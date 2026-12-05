"""Read existing management history after indexing; never repeats the failed value read."""
import datetime
from pathlib import Path
import diagnose_secret_readback as diag
from reconcile_exact_stage_stop import events

ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'test-output'/('query-denial-history-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')); out.mkdir(); diag.OUT=out
    identity=diag.read('identity',['sts','get-caller-identity'])
    if identity.get('Arn')!='arn:aws:iam::803964124311:user/tcss562-admin': raise SystemExit('Wrong identity')
    diag.read('get-events',['cloudtrail','lookup-events','--lookup-attributes','AttributeKey=EventName,AttributeValue=GetSecretValue',
        '--start-time','2026-11-27T04:12:00Z','--end-time','2026-11-27T04:17:00Z'],events)
    print(out)

if __name__=='__main__': main()
