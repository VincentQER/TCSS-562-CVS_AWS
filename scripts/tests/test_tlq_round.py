"""New round evidence: real Bash/Java conversion, HTTP doubles, and a preparation double. No SQL/AWS."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

from test_tlq_client import ROOT, BASH, JAVA, JAR, CLIENT, schema, server


class RoundClientTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        self.lock = ROOT / ".local-round.lock"
        if self.lock.exists():
            self.temporary.cleanup()
            self.skipTest("An existing round lock must not be changed by tests")
        headers, fields = schema()
        self.csv = self.directory / "round-input.csv"
        with self.csv.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(headers)
            for amount in (" 1.235 ", " 1.235 ", "", "not-an-amount", "-2"):
                row = dict.fromkeys(fields, "")
                row.update(totalAmountOfPaymentUsdollars=amount, recipientState="WA", teachingHospitalName="Hospital")
                writer.writerow([row[field] for field in fields])
        self.environment = os.environ.copy()
        self.environment["TLQ_PYTHON"] = sys.executable
        self.environment["TLQ_AWS"] = "DO_NOT_CALL_AWS_IN_ROUND_TESTS"
        self.real_java = shutil.which(JAVA) or JAVA
        self.prepare_log = self.directory / "preparation-calls.txt"
        stub = self.directory / "java_stub.py"
        stub.write_text(
            "import json, os, subprocess, sys\nfrom pathlib import Path\n"
            "args=sys.argv[1:]\n"
            "if len(args)>2 and args[2]=='edu.uw.tcss562.tlq.LocalRoundPrepareMain':\n"
            " p=Path(os.environ['ROUND_PREPARE_LOG'])\n"
            " with p.open('a') as f: f.write('prepare\\n')\n"
            " failed=os.environ.get('ROUND_FAIL_PREPARE')=='1'\n"
            " Path(args[3]).write_text(json.dumps({'status':'FAILED' if failed else 'PASSED','ddlElapsedMs':1.25}))\n"
            " sys.exit(1 if failed else 0)\n"
            "sys.exit(subprocess.call([os.environ['ROUND_REAL_JAVA'],*args]))\n", encoding="utf-8")
        if os.name == "nt":
            wrapper = self.directory / "java-stub.cmd"
            wrapper.write_text(f'@echo off\n"{sys.executable}" "{stub}" %*\n', encoding="utf-8")
        else:
            wrapper = self.directory / "java-stub"
            wrapper.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{stub}" "$@"\n', encoding="utf-8")
            wrapper.chmod(0o700)
        self.environment.update(TLQ_JAVA=str(wrapper), ROUND_REAL_JAVA=self.real_java, ROUND_PREPARE_LOG=str(self.prepare_log))

    def tearDown(self):
        if os.environ.get("TLQ_TEST_ARTIFACTS"):
            destination = Path(os.environ["TLQ_TEST_ARTIFACTS"]) / ("round-" + self.directory.name)
            shutil.copytree(self.directory, destination)
        # Only our known empty lock directory can have been created after setUp's absence check.
        if self.lock.is_dir(): self.lock.rmdir()
        self.temporary.cleanup()

    def run_round(self, base):
        return subprocess.run([BASH, str(ROOT / "scripts/tlq-round.sh"), "--local-db-user", "local_test_user",
            "--csv", str(self.csv), "--auth", "none", "--batch-size", "2", "--jar", str(JAR),
            "--transform-url", base + "/transform", "--load-url", base + "/load", "--query-url", base + "/query",
            "--output-root", str(self.directory / "runs")], cwd=ROOT, env=self.environment,
            capture_output=True, timeout=90)

    def summary(self):
        return json.loads(next((self.directory / "runs").glob("*/summary.json")).read_text(encoding="utf-8"))

    def test_success_prepares_once_keeps_duplicates_sources_three_queries_and_timers(self):
        with server("round-success", self.directory) as (base, state):
            result = self.run_round(base)
        self.assertEqual(0, result.returncode, result.stderr.decode(errors="replace"))
        self.assertEqual(["prepare"], self.prepare_log.read_text().splitlines())
        self.assertEqual(["/transform", "/load"] * 3 + ["/query"] * 3, state["calls"])
        self.assertEqual(5, len(state["loaded"]))
        self.assertEqual(state["loaded"][0], state["loaded"][1])
        self.assertEqual([f"round-input.csv#batch-{i:06d}" for i in (1, 2, 3)], state["sources"])
        summary = self.summary()
        self.assertEqual("PASSED", summary["status"])
        self.assertEqual(1.25, summary["preparationElapsedMs"])
        self.assertGreater(summary["tlqElapsedMs"], 0)
        self.assertGreater(summary["totalElapsedMs"], summary["tlqElapsedMs"])
        self.assertEqual(["overall", "state", "hospital"], [step["queryName"] for step in summary["steps"] if step["stage"] == "query"])
        run_directory = next((self.directory / "runs").glob("run-*"))
        # The HTTP double's independent decimal reference checks the client preserves teammate labels and values.
        for label in ("overall", "state", "hospital"):
            payload = json.loads((run_directory / "responses" / ("query-" + label + ".json")).read_text())
            self.assertEqual(5, payload["results"][0]["record_count"])
            self.assertEqual("0.48", payload["results"][0]["total_amount"])
        self.assertTrue(summary["timingComplete"])
        self.assertEqual(3, summary["handoffLatencyMs"]["sampleCount"])
        for stage in ("transform", "load", "query"):
            self.assertEqual({"sampleCount": 3, "min": 1.25, "max": 1.25, "avg": 1.25}, summary["functionProcessingMs"][stage])
        timing = [json.loads(line) for line in (run_directory / "timing.jsonl").read_text().splitlines()]
        self.assertEqual(9, len(timing))
        self.assertTrue(all(item["runId"] == summary["runId"] for item in timing))
        self.assertFalse(self.lock.exists())

    def test_uncertain_commit_stops_without_query_or_retry_and_blocks_another_round(self):
        with server("round-load-disconnect", self.directory) as (base, state):
            first = self.run_round(base)
            second = self.run_round(base)
        self.assertNotEqual(0, first.returncode)
        self.assertNotEqual(0, second.returncode)
        self.assertEqual(["/transform", "/load"], state["calls"])
        self.assertEqual(["prepare"], self.prepare_log.read_text().splitlines())
        summary = self.summary()
        self.assertEqual("FAILED", summary["status"])
        self.assertEqual("UNKNOWN_STOP_RUN", summary["failedSteps"][0]["commitOutcome"])
        self.assertTrue(self.lock.is_dir())

    def test_preparation_failure_prevents_any_http_request(self):
        self.environment["ROUND_FAIL_PREPARE"] = "1"
        with server("round-success", self.directory) as (base, state):
            result = self.run_round(base)
        self.assertNotEqual(0, result.returncode)
        self.assertEqual([], state["calls"])
        self.assertEqual(["prepare"], self.prepare_log.read_text().splitlines())
        self.assertEqual("FAILED", self.summary()["status"])
        self.assertTrue(self.lock.is_dir())

    def test_active_lock_rejects_start_before_preparation(self):
        self.lock.mkdir()
        result = self.run_round("http://127.0.0.1:1")
        self.assertNotEqual(0, result.returncode)
        self.assertFalse(self.prepare_log.exists())
        self.assertFalse((self.directory / "runs").exists())

    def test_round_clock_refuses_duplicate_preparation_or_failed_preparation(self):
        directory = self.directory
        CLIENT.write_json(directory / "run.json", {"roundMode": True})
        args = types.SimpleNamespace(boundary="preparation-start")
        CLIENT.round_clock(args, directory)
        with self.assertRaises(CLIENT.Failure): CLIENT.round_clock(args, directory)
        CLIENT.write_json(directory / "preparation.json", {"status": "FAILED"})
        args.boundary = "tlq-start"
        with self.assertRaises(CLIENT.Failure): CLIENT.round_clock(args, directory)


    def test_signed_negative_handoff_and_missing_metadata_are_distinct(self):
        from email.message import Message
        headers = Message()
        values = {"x-tlq-timing-version": "1", "x-tlq-handler-entry-epoch-ms": "1990",
                  "x-tlq-handler-processing-ms": "2.5", "x-tlq-run-id": "run-test",
                  "x-tlq-batch-id": "batch-000001", "x-tlq-transform-completed-epoch-ms": "2000",
                  "x-tlq-handoff-latency-ms": "-10"}
        for key, value in values.items(): headers[key] = value
        result = {"stage": "load", "httpStatus": 200}
        CLIENT.capture_timing(result, headers, "run-test", 1, "2000")
        self.assertEqual(-10, result["handoffLatencyMs"])
        self.assertTrue(result["negativeHandoffLatency"])
        self.assertEqual({"sampleCount": 2, "min": -10, "max": 4, "avg": -3}, CLIENT.statistics([-10, 4]))
        with self.assertRaises(CLIENT.Failure): CLIENT.capture_timing({"stage": "load"}, headers, "other-run", 1, "2000")
        missing = {"stage": "load"}
        CLIENT.capture_timing(missing, Message(), "run-test", 1)
        self.assertEqual("UNAVAILABLE", missing["timingStatus"])
        self.assertNotIn("handoffLatencyMs", missing)
        self.assertIsNone(CLIENT.statistics([])["avg"])

    def test_timing_headers_are_signed_with_synthetic_credentials(self):
        headers = CLIENT.signed_headers("https://example.lambda-url.us-east-2.on.aws/", b"[]",
            "application/json", "run-test", "us-east-2",
            {"AccessKeyId": "synthetic", "SecretAccessKey": "synthetic", "SessionToken": "synthetic"},
            timing_headers={"x-tlq-batch-id": "batch-000001", "x-tlq-transform-completed-epoch-ms": "2000"})
        self.assertIn("x-tlq-batch-id", headers["authorization"])
        self.assertIn("x-tlq-transform-completed-epoch-ms", headers["authorization"])


if __name__ == "__main__": unittest.main()
