"""Only new Ohio v2 boundaries; AWS, HTTP, JDBC preparation, and deployment are doubles."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("cloud_client", ROOT / "scripts/tlq_client.py")
CLIENT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CLIENT)
EXPECTED = "arn:aws:iam::803964124311:user/tlq-dev"


class CloudClientUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        (self.directory / "responses").mkdir()
        self.csv = self.directory / "input.csv"; self.csv.touch()
        self.jar = self.directory / "test.jar"; self.jar.touch()
        CLIENT.write_json(self.directory / "run.json", {"runId": "run-cloud-test", "startedAt": CLIENT.now(),
            "startedPerfNs": time.perf_counter_ns(), "status": "RUNNING"})
        self.args = types.SimpleNamespace(round_mode=True, csv=str(self.csv), jar=str(self.jar), java="DO_NOT_CALL_JAVA",
            query_file="", batch_size="200", timeout="60", auth="aws-iam", profile="tcss562-dev",
            prepare_url="https://prepare123.lambda-url.us-east-2.on.aws", prepare_region="us-east-2")
        for stage in ("transform", "load", "query"):
            setattr(self.args, stage + "_url", f"https://{stage}123.lambda-url.us-east-2.on.aws")
            setattr(self.args, stage + "_region", "us-east-2")

    def tearDown(self): self.temporary.cleanup()

    def prepare_config(self):
        with patch.object(CLIENT, "aws_json", side_effect=AssertionError("No AWS calls during local configuration")):
            CLIENT.prepare(self.args, self.directory)
        CLIENT.round_clock(types.SimpleNamespace(boundary="preparation-start"), self.directory)

    def request_args(self):
        return types.SimpleNamespace(stage="prepare-round", batch_index=None, expected_count=None, query_name="",
            input=str(self.directory / "prepare-round-request.json"), expected="")

    def acknowledgement(self, **changes):
        payload = dict(status="PASSED", stage="COMPLETE", runId="run-cloud-test", database="tcss562_sync_v2",
                       rulesVersion="teammate-payment-aggregates-v1", ddlElapsedMs=12.5)
        payload.update(changes)
        return payload

    def test_cloud_configuration_fixes_ohio_profile_regions_and_preparation_payload(self):
        self.prepare_config()
        config = CLIENT.read_config(self.directory)
        self.assertTrue(config["cloudRoundMode"])
        self.assertEqual("us-east-2", config["endpoints"]["prepare-round"]["region"])
        self.assertEqual({"operation": "prepare", "acknowledgeDdlAutoCommit": True},
            json.loads((self.directory / "prepare-round-request.json").read_bytes()))
        for attr, value in (("profile", "default"), ("auth", "none"), ("prepare_region", "us-west-2"), ("query_region", "us-west-2")):
            old = getattr(self.args, attr); setattr(self.args, attr, value)
            with self.assertRaises(CLIENT.Failure): CLIENT.prepare(self.args, self.directory)
            setattr(self.args, attr, old)

    def fake_aws(self, profile, region, arguments, sensitive=False):
        self.assertEqual(("tcss562-dev", "us-east-2"), (profile, region))
        if arguments[:2] == ["sts", "get-caller-identity"]: return {"Arn": EXPECTED, "Account": "803964124311"}
        return {"AccessKeyId": "SYNTHETIC", "SecretAccessKey": "SYNTHETIC", "SessionToken": "SYNTHETIC"}

    def transport(self, payload=None, failure=False):
        calls = []
        test = self
        class Response:
            code = 200
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, limit): return json.dumps(payload).encode()
        class Opener:
            def open(self, request, timeout):
                calls.append(request)
                test.assertEqual({"operation": "prepare", "acknowledgeDdlAutoCommit": True}, json.loads(request.data))
                test.assertIn("AWS4-HMAC-SHA256", request.get_header("Authorization"))
                if failure: raise OSError("synthetic disconnect")
                return Response()
        return Opener(), calls

    def test_signed_preparation_is_attempted_once_and_tlq_requires_matching_acknowledgement(self):
        self.prepare_config()
        opener, calls = self.transport(self.acknowledgement())
        with patch.object(CLIENT, "aws_json", side_effect=self.fake_aws), patch.object(CLIENT.urllib.request, "build_opener", return_value=opener):
            CLIENT.request(self.request_args(), self.directory)
            with self.assertRaises(CLIENT.Failure): CLIENT.request(self.request_args(), self.directory)
        self.assertEqual(1, len(calls))
        CLIENT.round_clock(types.SimpleNamespace(boundary="tlq-start"), self.directory)
        self.assertEqual("tlq-start", CLIENT.read_config(self.directory)["roundBoundary"])

    def test_wrong_database_acknowledgement_stops_before_tlq(self):
        self.prepare_config()
        opener, calls = self.transport(self.acknowledgement(database="tcss562_sync"))
        with patch.object(CLIENT, "aws_json", side_effect=self.fake_aws), patch.object(CLIENT.urllib.request, "build_opener", return_value=opener):
            with self.assertRaises(CLIENT.Failure): CLIENT.request(self.request_args(), self.directory)
        self.assertEqual(1, len(calls))
        self.assertFalse((self.directory / "preparation.json").exists())
        with self.assertRaises(Exception): CLIENT.round_clock(types.SimpleNamespace(boundary="tlq-start"), self.directory)

    def test_lost_preparation_response_stops_without_retry(self):
        self.prepare_config()
        opener, calls = self.transport(failure=True)
        with patch.object(CLIENT, "aws_json", side_effect=self.fake_aws), patch.object(CLIENT.urllib.request, "build_opener", return_value=opener):
            with self.assertRaises(CLIENT.Failure): CLIENT.request(self.request_args(), self.directory)
        self.assertEqual(1, len(calls))
        finished = [item for item in CLIENT.finished_metrics(self.directory) if item["phase"] == "FINISHED" and item["stage"] == "prepare-round"]
        self.assertEqual("UNKNOWN_STOP_RUN", finished[0]["preparationOutcome"])

    def test_wrong_identity_rejected_before_exporting_credentials_or_sending_request(self):
        self.prepare_config()
        with patch.object(CLIENT, "aws_json", return_value={"Arn": EXPECTED + "-wrong", "Account": "803964124311"}) as aws:
            with patch.object(CLIENT.urllib.request, "build_opener", side_effect=AssertionError("No HTTP allowed")):
                with self.assertRaises(CLIENT.Failure): CLIENT.request(self.request_args(), self.directory)
        self.assertEqual(1, aws.call_count)


class CloudBashUpgradeTests(unittest.TestCase):
    def test_bash_prepares_once_before_batches_and_stops_on_preparation_failure(self):
        lock = ROOT / ".local-round.lock"
        if lock.exists(): self.skipTest("Do not disturb an existing operator lock")
        bash = os.environ.get("TLQ_BASH", "C:/Program Files/Git/usr/bin/bash.exe" if os.name == "nt" else "bash")
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            stub = directory / "stub.py"
            stub.write_text("""import json, os, sys
from pathlib import Path
args=sys.argv[2:]
command=args[0]
def value(flag): return args[args.index(flag)+1]
log=Path(os.environ['CLOUD_STAGE_LOG'])
label=command
if command=='request': label=value('--stage')+(':'+value('--query-name') if '--query-name' in args else '')
if command=='round-clock': label=value('--boundary')
with log.open('a') as stream: stream.write(label+'\\n')
if command=='init':
 run=Path(value('--output-root'))/'run-stub'; run.mkdir(parents=True); print(run.as_posix())
if command=='batch':
 (Path(value('--run-dir'))/'batches.tsv').write_text('1\\t1\\ta.csv\\ta.json\\n2\\t1\\tb.csv\\tb.json\\n')
if command=='request' and value('--stage')=='prepare-round' and os.environ.get('CLOUD_FAIL_PREPARE')=='1': sys.exit(1)
""", encoding="utf-8")
            wrapper = directory / ("python-stub.cmd" if os.name == "nt" else "python-stub")
            wrapper.write_text(f'@echo off\n"{sys.executable}" "{stub}" %*\n' if os.name == "nt" else
                f'#!/bin/sh\nexec "{sys.executable}" "{stub}" "$@"\n', encoding="utf-8")
            if os.name != "nt": wrapper.chmod(0o700)
            try:
                for fail in (False, True):
                    log = directory / ("failed.log" if fail else "success.log")
                    env = dict(os.environ, TLQ_PYTHON=str(wrapper), TLQ_JAVA="DO_NOT_CALL_LOCAL_PREPARATION",
                        TLQ_AWS="DO_NOT_CALL_AWS", CLOUD_STAGE_LOG=str(log), CLOUD_FAIL_PREPARE="1" if fail else "0")
                    result = subprocess.run([bash, str(ROOT / "scripts/tlq-round.sh"), "--csv", "fixture.csv",
                        "--auth", "aws-iam", "--profile", "tcss562-dev", "--region", "us-east-2",
                        "--prepare-url", "https://prepare123.lambda-url.us-east-2.on.aws",
                        "--transform-url", "https://transform123.lambda-url.us-east-2.on.aws",
                        "--load-url", "https://load123.lambda-url.us-east-2.on.aws",
                        "--query-url", "https://query123.lambda-url.us-east-2.on.aws",
                        "--output-root", str(directory / ("failed" if fail else "success"))], cwd=ROOT,
                        env=env, capture_output=True, timeout=180)
                    stages = log.read_text().splitlines()
                    if fail:
                        self.assertNotEqual(0, result.returncode)
                        self.assertEqual(["init", "prepare", "batch", "preparation-start", "prepare-round", "finalize"], stages)
                        self.assertTrue(lock.is_dir())
                    else:
                        self.assertEqual(0, result.returncode, result.stderr.decode(errors="replace"))
                        self.assertEqual(["init", "prepare", "batch", "preparation-start", "prepare-round", "tlq-start",
                            "transform", "load", "transform", "load", "query:overall", "query:state", "query:hospital", "tlq-end", "finalize"], stages)
                        self.assertFalse(lock.exists())
            finally:
                if lock.is_dir(): lock.rmdir()


class CloudDeploymentUpgradeTests(unittest.TestCase):
    def test_existing_application_deploy_path_binds_only_v2_with_existing_secrets(self):
        spec = importlib.util.spec_from_file_location("v2_deploy", ROOT / "deployment/aurora/deploy.py")
        deploy = importlib.util.module_from_spec(spec); spec.loader.exec_module(deploy)
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); (directory / "lambda.zip").touch()
            base = {kind + suffix: kind + suffix for kind in ("Load", "Query") for suffix in ("RoleArn", "SecretArn")}
            infra = {"Host": "writer.example.rds.amazonaws.com", "AppGroupId": "sg-test"}
            with patch.object(deploy, "OUT", directory), patch.object(deploy, "outputs", side_effect=lambda name: base if name == "foundation" else infra):
                with patch.object(deploy, "aws", return_value={}) as calls:
                    deploy.deploy_functions({"SubnetIds": ["subnet-test"], "LambdaMemoryMiB": 512,
                        "LambdaTimeoutSeconds": 30, "ReservedConcurrency": 2})
            creates = [call.args for call in calls.call_args_list if call.args[:2] == ("lambda", "create-function")]
            self.assertEqual(2, len(creates))
            for args in creates:
                environment = json.loads(args[args.index("--environment") + 1])["Variables"]
                self.assertEqual("tcss562_sync_v2", environment["DB_NAME"])
                self.assertEqual("payments_raw", environment["DB_TABLE"])
                self.assertIn(environment["DB_SECRET_ARN"], ("LoadSecretArn", "QuerySecretArn"))
                self.assertNotIn("MASTER_SECRET_ARN", environment)


if __name__ == "__main__": unittest.main()
