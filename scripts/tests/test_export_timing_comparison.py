"""Synthetic file-only comparison export tests."""
import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from export_timing_comparison import export

class ExportTest(unittest.TestCase):
    def fixture(self,path):
        (path/'run.json').write_text(json.dumps({'runId':'synthetic','batchSize':200}))
        rows=[{'stepId':'t','runId':'synthetic','stage':'transform','status':'PASSED','batchId':'batch-1','batchIndex':1,'handlerProcessingMs':2,'transformCompletedEpochMs':100},
              {'stepId':'l','runId':'synthetic','stage':'load','status':'PASSED','batchId':'batch-1','batchIndex':1,'handlerProcessingMs':3,'transformCompletedEpochMs':100,'loadHandlerEntryEpochMs':99,'handoffLatencyMs':-1}]
        (path/'timing.jsonl').write_text('\n'.join(json.dumps(r) for r in rows))
        (path/'summary.json').write_text(json.dumps({'runId':'synthetic','steps':rows+[{'stage':'query','stepId':'q'}],'roundPreparationThroughFinalQueryElapsedMs':10}))
    def test_negative_retained_and_missing_function_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.fixture(p); result=export(p)
            self.assertEqual(-1,result['handoffLatencyMs']['min']); self.assertEqual(1,result['handoffLatencyMs']['negativeCount'])
            self.assertEqual(1,result['functionProcessingMs']['query']['missingOrFailedCount'])
            self.assertIsNone(result['actualRuntimeConfiguration'])
    def test_missing_timing_row_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.fixture(p)
            (p/'timing.jsonl').write_text((p/'timing.jsonl').read_text().splitlines()[0])
            self.assertEqual(1,export(p)['handoffLatencyMs']['missingOrInvalidCount'])
    def test_wrong_round_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.fixture(p)
            (p/'run.json').write_text(json.dumps({'runId':'wrong'}))
            with self.assertRaises(ValueError): export(p)

if __name__=='__main__': unittest.main()
