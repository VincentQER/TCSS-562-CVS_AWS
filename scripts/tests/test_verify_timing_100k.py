"""Read-only exact-input reference checks and synthetic saved-run verification; no AWS/SQL."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("verify_timing_100k", ROOT / "scripts/verify_timing_100k.py")
VERIFY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFY)


class TimingProbeVerifierTests(unittest.TestCase):
    def test_exact_ascii_case_insensitive_grouping_preserves_spaces_and_nulls(self):
        self.assertEqual(VERIFY.group_key("Hospital"), VERIFY.group_key("HOSPITAL"))
        self.assertNotEqual(VERIFY.group_key("Hospital "), VERIFY.group_key("Hospital"))
        self.assertNotEqual(VERIFY.group_key(None), VERIFY.group_key(""))
        with self.assertRaisesRegex(ValueError, "UNSUPPORTED_NON_ASCII_GROUP_LABEL"):
            VERIFY.group_key("\u00e9")

    @classmethod
    def setUpClass(cls):
        cls.reference = VERIFY.source_reference(ROOT / "test-data/100K_RECORDS.csv")

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        (self.directory / "batches").mkdir()
        (self.directory / "responses").mkdir()
        self.steps = [{"stage": "prepare-round", "status": "PASSED", "stepId": "prepare"}]
        self.timing = []
        for index in range(1, 501):
            for stage in ("transform", "load"):
                item = {"stage": stage, "status": "PASSED", "stepId": f"{stage}-{index}", "runId": "synthetic-run",
                        "batchIndex": index, "batchId": f"batch-{index:06d}", "timingStatus": "AVAILABLE",
                        "handlerProcessingMs": 1.25, "handlerEntryEpochMs": 1990, "transformCompletedEpochMs": 2000}
                if stage == "load":
                    item.update(loadHandlerEntryEpochMs=1990, handoffLatencyMs=-10, negativeHandoffLatency=True)
                self.timing.append(item)
                self.steps.append(item)
        for name, dimension in VERIFY.DIMENSIONS.items():
            item = {"stage": "query", "queryName": name, "status": "PASSED", "stepId": name,
                    "runId": "synthetic-run", "timingStatus": "AVAILABLE", "handlerProcessingMs": 1.25}
            self.timing.append(item)
            self.steps.append(item)
            rows = []
            for label, (count, amount) in self.reference[name].items():
                row = {"record_count": count, "total_amount": str(amount)}
                if dimension:
                    row[dimension] = label
                rows.append(row)
            self.write(f"responses/query-{name}.json", {"runId": "synthetic-run", "rulesVersion": "teammate-payment-aggregates-v1", "results": rows})
        self.write("run.json", {"runId": "synthetic-run", "batchSize": 200})
        self.write("batches/manifest.json", {"totalRecords": 99998, "batches": [{"recordCount": count} for count in [200] * 499 + [198]]})
        self.save()

    def tearDown(self):
        self.temporary.cleanup()

    def write(self, name, value):
        (self.directory / name).write_text(json.dumps(value), encoding="utf-8")

    def save(self):
        self.write("summary.json", {"status": "PASSED", "timingComplete": True, "runId": "synthetic-run",
                   "failedSteps": [], "unfinishedSteps": [], "acknowledgedRecords": 99998, "successfulLoadBatches": 500, "steps": self.steps})
        (self.directory / "timing.jsonl").write_text("".join(json.dumps(item) + "\n" for item in self.timing), encoding="utf-8")

    def test_complete_saved_run_checks_all_groups_and_preserves_negative_latency(self):
        report = VERIFY.verify_run(self.directory, self.reference)
        self.assertEqual([1, 56, 136], [report["queries"][name]["groupsChecked"] for name in VERIFY.DIMENSIONS])
        self.assertEqual(500, report["negativeHandoffSamples"])

    def test_wrong_source_hash_is_rejected(self):
        path = self.directory / "wrong.csv"
        path.write_text("synthetic", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "WRONG_100K_SOURCE_HASH"):
            VERIFY.source_reference(path)

    def test_duplicate_or_null_and_empty_groups_remain_distinct(self):
        row = {"label": "", "record_count": 1, "total_amount": "1.00"}
        with self.assertRaises(ValueError):
            VERIFY.groups([row, row], "label")
        self.assertEqual(2, len(VERIFY.groups([row, dict(row, label=None)], "label")))

    def test_changed_count_sum_or_missing_group_fails_independent_comparison(self):
        path = self.directory / "responses/query-state.json"
        original = VERIFY.read_json(path)
        for kind in ("count", "sum", "group"):
            response = copy.deepcopy(original)
            if kind == "count": response["results"][0]["record_count"] += 1
            elif kind == "sum": response["results"][0]["total_amount"] = "999999.99"
            else: response["results"].pop()
            self.write("responses/query-state.json", response)
            with self.assertRaisesRegex(ValueError, "QUERY_GROUP_COUNT_OR_SUM_MISMATCH"):
                VERIFY.verify_run(self.directory, self.reference)

    def test_mismatched_t1_or_dropped_timing_sample_is_rejected(self):
        self.timing[1]["transformCompletedEpochMs"] += 1
        self.save()
        with self.assertRaisesRegex(ValueError, "HANDOFF_DIFFERENCE_MISMATCH"):
            VERIFY.verify_run(self.directory, self.reference)
        self.timing.pop()
        self.save()
        with self.assertRaisesRegex(ValueError, "TIMING_SAMPLE_COUNT_MISMATCH"):
            VERIFY.verify_run(self.directory, self.reference)


if __name__ == "__main__":
    unittest.main()
