"""File-only permission delta guard; no AWS, SQL or credentials."""
import copy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from prepare_query_metadata_repair import repair,RESOURCE

class MetadataRepairTest(unittest.TestCase):
    def test_only_describe_scope_changes_and_query_value_read_remains_ungranted(self):
        before,after=repair()
        restored=copy.deepcopy(after)
        statement=next(s for s in restored['Statement'] if s['Sid']=='DescribeOnlyKnownSecretsAndMissingQuery')
        self.assertEqual('secretsmanager:DescribeSecret',statement['Action'])
        statement['Resource'].remove(RESOURCE)
        self.assertEqual(before,restored)
        reads=[s for s in after['Statement'] if s['Action']=='secretsmanager:GetSecretValue']
        self.assertEqual(3,len(reads))
        for s in reads:
            self.assertNotIn('?',s['Resource']); self.assertNotIn('*',s['Resource']); self.assertNotIn('/query',s['Resource'])

if __name__=='__main__': unittest.main()
