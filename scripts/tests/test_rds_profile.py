"""RDS metadata/HTTP/credential doubles only; no real AWS, SQL, Prepare or data run."""
import copy
import hashlib
import json
import os
import subprocess
from pathlib import Path
import types
import unittest
from unittest.mock import patch
import test_cloud_round_upgrade as CLOUD
CLIENT, EXPECTED = CLOUD.CLIENT, CLOUD.EXPECTED
import rds_profile as RDS


def target():
    functions = {}
    for stage, role in RDS.STAGES.items():
        functions[stage] = {"name": "tcss562-sync-" + ("prepare-round" if role == "prepare" else role),
                            "codeSha256": "A" * 43 + "=", "url": f"https://{role}123.lambda-url.us-east-2.on.aws/"}
        if stage != "transform":
            functions[stage]["secretArn"] = f"arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/{role}-ABCDEF"
    return {"profile": RDS.PROFILE, "database": RDS.DATABASE, "instanceIdentifier": "tcss562-sync-rds-mysql",
            "endpoint": "tcss562-sync-rds-mysql.example.us-east-2.rds.amazonaws.com", "functions": functions}


def settings():
    return {"status": "APPROVED", "joeSettingsMatched": True, "businessRulesCompatible": True,
            "global": {"character_set_server": "utf8mb4", "collation_server": "utf8mb4_0900_ai_ci", "sql_mode": "STRICT_TRANS_TABLES",
                       "time_zone": "UTC", "system_time_zone": "UTC", "lower_case_table_names": "0", "default_storage_engine": "InnoDB"},
            "session": {"character_set_client": "utf8mb4", "character_set_connection": "utf8mb4", "collation_connection": "utf8mb4_0900_ai_ci", "sql_mode": "STRICT_TRANS_TABLES", "time_zone": "UTC"},
            "schema": {"character_set": "utf8mb4", "collation": "utf8mb4_0900_ai_ci"}}


def database(t):
    return {"Engine": "mysql", "Version": "8.4.11", "Class": "db.m7g.xlarge", "MultiAZ": False, "Storage": "gp3",
            "GiB": 20, "Iops": 3000, "Throughput": 125, "Status": "available", "Endpoint": t["endpoint"],
            "Port": 3306, "Public": False, "Encrypted": True, "MaxGiB": 0, "Pending": {}, "ParameterGroups": [{"ParameterApplyStatus": "in-sync"}]}


class RdsClientTests(unittest.TestCase):
    setUp = CLOUD.CloudClientUpgradeTests.setUp
    tearDown = CLOUD.CloudClientUpgradeTests.tearDown
    request_args = CLOUD.CloudClientUpgradeTests.request_args
    transport = CLOUD.CloudClientUpgradeTests.transport

    def configure(self):
        self.t = target()
        self.target_path = self.directory / "target.json"
        self.settings_path = self.directory / "settings.json"
        CLIENT.write_json(self.target_path, self.t)
        CLIENT.write_json(self.settings_path, settings())
        self.args.database_profile = RDS.PROFILE
        self.args.rds_target_file = str(self.target_path)
        self.args.rds_settings_file = str(self.settings_path)
        for stage in RDS.STAGES:
            setattr(self.args, "prepare_url" if stage == "prepare-round" else stage + "_url", self.t["functions"][stage]["url"])
        with patch.object(CLIENT, "aws_json", side_effect=AssertionError("Configuration must stay offline")):
            CLIENT.prepare(self.args, self.directory)
        CLIENT.round_clock(types.SimpleNamespace(boundary="preparation-start"), self.directory)
        self.aws_calls = []

    def fake_aws(self, profile, region, arguments, sensitive=False):
        self.assertEqual(("tcss562-dev", "us-east-2"), (profile, region))
        self.aws_calls.append(arguments[:2])
        if arguments[:2] == ["sts", "get-caller-identity"]:
            return {"Arn": EXPECTED, "Account": "803964124311"}
        if arguments[:2] == ["configure", "export-credentials"]:
            return {"AccessKeyId": "SYNTHETIC", "SecretAccessKey": "SYNTHETIC", "SessionToken": "SYNTHETIC"}
        if arguments[0] == "rds":
            return self.db_override if hasattr(self, "db_override") else database(self.t)
        name = arguments[arguments.index("--function-name") + 1]
        stage = next(stage for stage, value in self.t["functions"].items() if value["name"] == name)
        item = self.t["functions"][stage]
        role = RDS.STAGES[stage]
        if arguments[1] == "get-function-url-config":
            return {"Arn": "arn:aws:lambda:us-east-2:803964124311:function:" + name, "URL": item["url"], "Auth": "AWS_IAM", "Mode": "BUFFERED"}
        handler = {"transform": "TransformUrlHandler", "load": "LoadUrlHandler", "query": "QueryUrlHandler", "prepare": "RoundPrepareUrlHandler"}[role]
        config = {} if role == "transform" else {"Profile": RDS.PROFILE, "Role": role, "Host": self.t["endpoint"], "ExpectedHost": self.t["endpoint"],
                 "Port": "3306", "Database": RDS.DATABASE, "Table": "payments_raw", "Secret": item["secretArn"], "Region": "us-east-2", "TLS": "VERIFY_IDENTITY"}
        if getattr(self, "mixed_prepare", False) and role == "prepare": config["Database"] = "tcss562_sync_v2"
        return {"Code": item["codeSha256"], "Revision": "synthetic-revision", "State": "Active", "Update": "Successful",
                "Handler": "edu.uw.tcss562.tlq." + handler + "::handleRequest", "Config": config}

    def test_complete_read_gate_precedes_only_prepare_and_records_target_evidence(self):
        self.configure()
        payload = {"status": "PASSED", "stage": "COMPLETE", "runId": "run-cloud-test", "database": RDS.DATABASE,
                   "rulesVersion": "teammate-payment-aggregates-v1", "ddlElapsedMs": 1.25}
        opener, calls = self.transport(payload)
        with patch.object(CLIENT, "aws_json", side_effect=self.fake_aws), patch.object(CLIENT.urllib.request, "build_opener", return_value=opener):
            CLIENT.request(self.request_args(), self.directory)
            with self.assertRaises(CLIENT.Failure): CLIENT.request(self.request_args(), self.directory)
        self.assertEqual(1, len(calls))
        config = CLIENT.read_config(self.directory)
        self.assertEqual(hashlib.sha256((self.directory / "rds-readiness.json").read_bytes()).hexdigest(), config["rdsReadinessSha256"])
        self.assertEqual(RDS.DATABASE, config["expectedDatabase"])
        self.assertGreaterEqual(next(item["readinessElapsedMs"] for item in CLIENT.finished_metrics(self.directory) if "readinessElapsedMs" in item), 0)
        self.assertEqual(4, sum(call == ["lambda", "get-function-configuration"] for call in self.aws_calls))
        self.assertLess(self.aws_calls.index(["rds", "describe-db-instances"]), self.aws_calls.index(["configure", "export-credentials"]))

    def test_old_aurora_prepare_binding_is_rejected_before_any_http_or_signing(self):
        self.configure(); self.mixed_prepare = True
        with patch.object(CLIENT, "aws_json", side_effect=self.fake_aws), patch.object(CLIENT.urllib.request, "build_opener", side_effect=AssertionError("No HTTP allowed")):
            with self.assertRaisesRegex(CLIENT.Failure, "RDS_MIXED_FUNCTION_TARGET"):
                CLIENT.request(self.request_args(), self.directory)
        self.assertNotIn(["configure", "export-credentials"], self.aws_calls)
        metric = CLIENT.finished_metrics(self.directory)[-1]
        self.assertFalse(metric["requestSent"])
        self.assertEqual("NOT_SENT", metric["preparationOutcome"])

    def test_wrong_capacity_or_storage_never_sends_prepare(self):
        for key, value in (("GiB", 400), ("Storage", "gp2"), ("Iops", 12000), ("Throughput", 500), ("MultiAZ", True)):
            with self.subTest(key=key):
                self.configure() if not hasattr(self, "t") else None
                with self.assertRaises(ValueError):
                    RDS.inspect(self.t, {s: {"url": i["url"]} for s, i in self.t["functions"].items()},
                                lambda args: dict(database(self.t), **{key: value}))

    def test_aurora_host_and_unconfirmed_or_conflicting_settings_fail_offline(self):
        self.configure()
        bad = copy.deepcopy(self.t); bad["endpoint"] = "tcss562-sync-aurora.cluster-example.us-east-2.rds.amazonaws.com"
        CLIENT.write_json(self.target_path, bad)
        with self.assertRaises(ValueError): RDS.load_target(self.target_path)
        for changes in ({"status": "PENDING"}, {"joeSettingsMatched": False}):
            CLIENT.write_json(self.settings_path, dict(settings(), **changes))
            with self.assertRaises(ValueError): RDS.load_settings(self.settings_path)
        bad_settings = settings(); bad_settings["session"]["sql_mode"] = "NO_BACKSLASH_ESCAPES"
        CLIENT.write_json(self.settings_path, bad_settings)
        with self.assertRaisesRegex(ValueError, "RDS_SQL_SEMANTICS_CONFLICT"): RDS.load_settings(self.settings_path)

    def test_legacy_aurora_result_cannot_be_relabelled_rds(self):
        from test_verify_timing_1k import TimingProbeVerifierTests, VERIFY
        TimingProbeVerifierTests.setUpClass()
        fixture = TimingProbeVerifierTests()
        fixture.setUp()
        try:
            with self.assertRaisesRegex(ValueError, "NOT_AN_RDS_RESULT"):
                VERIFY.verify_run(fixture.directory, fixture.reference, require_rds=True)
        finally:
            fixture.tearDown()


    def test_rds_saved_snapshot_and_statistics_are_verified_independently(self):
        from test_verify_timing_1k import TimingProbeVerifierTests, VERIFY
        self.configure()
        TimingProbeVerifierTests.setUpClass()
        fixture = TimingProbeVerifierTests()
        fixture.setUp()
        try:
            directory = fixture.directory
            fixture.write("rds-target.json", self.t)
            fixture.write("rds-settings.json", settings())
            ready = RDS.inspect(self.t, {s: {"url": v["url"]} for s, v in self.t["functions"].items()},
                                lambda args: self.fake_aws("tcss562-dev", "us-east-2", args))
            fixture.write("rds-readiness.json", ready)
            config = VERIFY.read_json(directory / "run.json")
            meta = {"databaseProfile": RDS.PROFILE, "experimentPlatform": "RDS_MYSQL_COMMUNITY",
                    "rdsTargetSha256": VERIFY.digest(directory / "rds-target.json"),
                    "rdsReadinessSha256": VERIFY.digest(directory / "rds-readiness.json"),
                    "rdsSettingsSha256": VERIFY.digest(directory / "rds-settings.json")}
            config.update(meta, rdsTarget=self.t, rdsSettings=RDS.load_settings(directory / "rds-settings.json"))
            fixture.write("run.json", config)
            summary = VERIFY.read_json(directory / "summary.json")
            summary.update(meta, functionProcessingMs={stage: {"sampleCount": count, "min": 1.25, "max": 1.25, "avg": 1.25}
                           for stage, count in [("transform", 5), ("load", 5), ("query", 3)]},
                           handoffLatencyMs={"sampleCount": 5, "min": -10, "max": -10, "avg": -10})
            fixture.write("summary.json", summary)
            verified = VERIFY.verify_run(directory, fixture.reference, require_rds=True)
            self.assertEqual("RDS_MYSQL_COMMUNITY", verified["rdsProvenance"]["platform"])
            self.assertEqual(5, verified["negativeHandoffSamples"])
            # A valid RDS envelope must not hide wrong/missing business results.
            for name in VERIFY.DIMENSIONS:
                original_response = VERIFY.read_json(directory / f"responses/query-{name}.json")
                bad_response = copy.deepcopy(original_response)
                bad_response["results"][0]["total_amount"] = "14493.05"
                fixture.write(f"responses/query-{name}.json", bad_response)
                with self.assertRaisesRegex(ValueError, "QUERY_GROUP_COUNT_OR_SUM_MISMATCH"):
                    VERIFY.verify_run(directory, fixture.reference, require_rds=True)
                bad_response = copy.deepcopy(original_response)
                bad_response["results"].pop()
                fixture.write(f"responses/query-{name}.json", bad_response)
                with self.assertRaisesRegex(ValueError, "QUERY_GROUP_COUNT_OR_SUM_MISMATCH"):
                    VERIFY.verify_run(directory, fixture.reference, require_rds=True)
                fixture.write(f"responses/query-{name}.json", original_response)
            summary["handoffLatencyMs"]["avg"] = 0
            fixture.write("summary.json", summary)
            with self.assertRaisesRegex(ValueError, "TIMING_STATISTICS_MISMATCH"):
                VERIFY.verify_run(directory, fixture.reference, require_rds=True)
        finally:
            fixture.tearDown()


    def test_rds_cannot_be_selected_via_unlocked_legacy_entry(self):
        root = Path(__file__).resolve().parents[2]
        bash = os.environ.get("TLQ_BASH", "C:/Program Files/Git/bin/bash.exe" if os.name == "nt" else "bash")
        result = subprocess.run([bash, str(root / "scripts/tlq-sync.sh"), "--database-profile", RDS.PROFILE],
                                capture_output=True, timeout=10, env=dict(os.environ, TLQ_AWS="DO_NOT_CALL_AWS"))
        self.assertEqual(2, result.returncode)
        self.assertIn(b"locked round entry", result.stderr)


if __name__ == "__main__": unittest.main()
