"""Local recovery receipt integrity and bootstrap guards; no AWS calls."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from execute_rds_release import Release
from execute_rds_recovery import Recovery, PREPARE, VERSION

class ReceiptTest(unittest.TestCase):
    def test_recovery_receipt_keeps_original_created_and_reused_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Release(tmp); p=Path(tmp)
            result={'status':'RECOVERED','stage':'COMPLETE','initializationId':r.id,
                'createdSecretArns':{'load':'load-ABC123','query':'query-ABC123'},
                'applicationSecretArns':{'prepare':PREPARE,'load':'load-ABC123','query':'query-ABC123'},'reusedSecretArns':{'prepare':PREPARE}}
            r.save('recover-response.json',result)
            r.save('recovery-complete.json',{'responseSha256':hashlib.sha256((p/'recover-response.json').read_bytes()).hexdigest()})
            view=r.initialization_result()
            self.assertEqual(PREPARE,view['createdSecretArns']['prepare'])
            self.assertNotIn('prepare',json.loads((p/'recover-response.json').read_text())['createdSecretArns'])
            self.assertFalse((p/'initialize-response.json').exists())
            r.save('recover-response.json',dict(result,status='STOPPED'))
            with self.assertRaises(RuntimeError): r.initialization_result()
    def test_final_packages_validate_locally(self):
        with tempfile.TemporaryDirectory() as tmp:
            Recovery(tmp).packages()
    def test_exact_recovery_uses_distinct_receipt_without_fabricating_initialize(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=Release(tmp); p=Path(tmp)
            arns={'prepare':PREPARE,'load':'load-ABC123','query':'query-ABC123'}
            result={'status':'EXACT_RECOVERED','stage':'COMPLETE','initializationId':r.id,'createdSecretArns':{},
                'applicationSecretArns':arns,'reusedSecretArns':arns,'queryCreationReceiptSha256':'f'*64}
            r.save('resumeExactRecovery-response.json',result)
            r.save('exact-recovery-complete.json',{'responseSha256':hashlib.sha256((p/'resumeExactRecovery-response.json').read_bytes()).hexdigest(),'queryCreationReceiptSha256':'f'*64})
            self.assertEqual(arns,r.initialization_result()['createdSecretArns'])
            self.assertFalse((p/'initialize-response.json').exists())
            self.assertFalse((p/'initialize-complete.json').exists())

if __name__=='__main__': unittest.main()
