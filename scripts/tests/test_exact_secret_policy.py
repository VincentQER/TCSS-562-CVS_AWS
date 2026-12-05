"""File-only exact ARN/version policy and staged receipt generation tests."""
import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import prepare_exact_secret_policy as P

class ExactPolicyTest(unittest.TestCase):
    def test_existing_phase_has_no_wildcard_secret_reads_or_tag_dependency(self):
        policy=P.policy(); reads=[s for s in policy['Statement'] if s['Action']=='secretsmanager:GetSecretValue']
        self.assertEqual(3,len(reads))
        for s in reads:
            self.assertNotIn('*',s['Resource']); self.assertNotIn('?',s['Resource'])
            self.assertFalse(any('ResourceTag' in k for k in s.get('Condition',{}).get('StringEquals',{})))
        create=next(s for s in policy['Statement'] if s['Sid']=='CreateOnlyTaggedQuerySecret')
        self.assertEqual([P.PREFIX+'tcss562-sync/rds-v1/query-??????'],create['Resource'])
        for role in P.PINS:
            s=next(s for s in reads if s['Sid']=='ReadExact'+role.title()+'Version')
            self.assertEqual(P.PINS[role][1],s['Condition']['StringEquals']['secretsmanager:VersionId'])
    def receipt(self):
        arn=P.PREFIX+'tcss562-sync/rds-v1/query-QRY123'
        return {'status':'QUERY_CREATED_AWAITING_EXACT_AUTHORIZATION','initializationId':P.ID,'ddlMayHaveCommitted':False,
            'queryCreatedArn':arn,'queryCreatedVersionId':P.query_token(),'createdSecretArns':{'query':arn},
            'completedStages':['SECRET:query'],'administratorExactAuthorizationRequired':True}
    def test_query_grant_requires_real_receipt_and_removes_creation_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'receipt.json'; path.write_text(json.dumps(self.receipt()))
            policy,inspect,resume=P.from_receipt(path)
            self.assertTrue(all('secretsmanager:CreateSecret' not in (s['Action'] if isinstance(s['Action'],list) else [s['Action']]) for s in policy['Statement']))
            self.assertEqual('inspectExactRecovery',inspect['operation']); self.assertEqual('resumeExactRecovery',resume['operation'])
            self.assertEqual(64,len(inspect['queryCreationReceiptSha256']))
            wrong=self.receipt(); wrong['queryCreatedArn']=P.PINS['load'][0]; path.write_text(json.dumps(wrong))
            with self.assertRaises(ValueError): P.from_receipt(path)
    def test_stopped_or_uncertain_receipts_cannot_produce_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            for field,value in [('status','STOPPED'),('ddlMayHaveCommitted',True),('queryCreatedVersionId','unconfirmed')]:
                receipt=self.receipt(); receipt[field]=value
                path=Path(tmp)/'receipt.json'; path.write_text(json.dumps(receipt))
                with self.assertRaises(ValueError): P.from_receipt(path)

if __name__=='__main__': unittest.main()
