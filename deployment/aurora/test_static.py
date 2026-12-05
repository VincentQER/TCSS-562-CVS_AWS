"""Offline deployment checks; all subprocess/AWS calls in tests are intercepted."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import deploy
import generate_templates as generate


class StaticTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parent
        deploy.select_identity(False)
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def read(self, name):
        return json.loads((self.root / name).read_text(encoding="utf-8"))

    def valid_config(self):
        value = self.read("config.example.json")
        value.update(EngineVersion="8.4.mysql_aurora.8.4.999", SubnetIds=["subnet-aaa", "subnet-bbb"])
        return value

    def test_example_requires_engine_and_has_no_write_approval(self):
        with self.assertRaises(deploy.Stop), patch.object(deploy, "aws", side_effect=AssertionError("No AWS")):
            deploy.config(self.root / "config.example.json")
        cfg = self.read("config.example.json")
        for key in ("NetworkReviewed", "SchemaReviewed", "EngineVersionConfirmed"):
            self.assertFalse(cfg[key])

    def test_templates_have_valid_references_and_required_engine(self):
        for name in ("admin-foundation.template.json", "infrastructure.template.json"):
            template = self.read(name)
            known = set(template["Resources"]) | set(template.get("Parameters", {}))
            def walk(item):
                if isinstance(item, dict):
                    if "Ref" in item: self.assertIn(item["Ref"], known)
                    if "Fn::GetAtt" in item: self.assertIn(item["Fn::GetAtt"][0], template["Resources"])
                    for value in item.values(): walk(value)
                elif isinstance(item, list):
                    for value in item: walk(value)
            walk(template)
            self.assertLess((self.root / name).stat().st_size, 51200)
        infra = self.read("infrastructure.template.json")
        self.assertNotIn("Default", infra["Parameters"]["EngineVersion"])
        resources = infra["Resources"]
        writers = [r for r in resources.values() if r["Type"] == "AWS::RDS::DBInstance"]
        self.assertEqual(1, len(writers)); self.assertFalse(writers[0]["Properties"]["PubliclyAccessible"])
        self.assertEqual("db.t4g.large", writers[0]["Properties"]["DBInstanceClass"])
        self.assertEqual("aurora", resources["Cluster"]["Properties"]["StorageType"])
        self.assertEqual("Snapshot", resources["Cluster"]["DeletionPolicy"])

    def test_database_ingress_is_only_project_lambda_group(self):
        resources = self.read("infrastructure.template.json")["Resources"]
        ingress = [r["Properties"] for r in resources.values() if r["Type"] == "AWS::EC2::SecurityGroupIngress"
                   and r["Properties"]["GroupId"] == {"Ref": "DatabaseGroup"}]
        self.assertEqual(1, len(ingress)); self.assertEqual(3306, ingress[0]["FromPort"])
        self.assertEqual({"Ref": "AppGroup"}, ingress[0]["SourceSecurityGroupId"])
        self.assertNotIn("CidrIp", ingress[0])
        self.assertTrue(resources["SecretsEndpoint"]["Properties"]["PrivateDnsEnabled"])

    def test_runtime_roles_do_not_read_admin_secret(self):
        resources = self.read("admin-foundation.template.json")["Resources"]
        for kind in ("Load", "Query"):
            statements = resources[kind + "Role"]["Properties"]["Policies"][0]["PolicyDocument"]["Statement"]
            secrets = [s for s in statements if "secretsmanager:GetSecretValue" in s["Action"]]
            self.assertEqual([{ "Ref": kind + "Secret" }], secrets[0]["Resource"])

    def statements_for(self, name, action):
        return [s for s in self.read(name)["Statement"] if action in s["Action"]]

    def all_developer_statements(self):
        return [s for p in self.root.glob("developer-*.review.json")
                for s in json.loads(p.read_text())["Statement"]]

    def test_developer_has_no_infrastructure_secret_or_init_authority(self):
        statements = self.all_developer_statements()
        actions = {a for s in statements for a in s["Action"]}
        self.assertEqual({"iam:GetRole", "iam:PassRole"}, {a for a in actions if a.startswith("iam:")})
        self.assertFalse(any(a.startswith(("rds:", "secretsmanager:", "kms:", "ec2:")) for a in actions))
        self.assertNotIn("cloudformation:CreateStack", actions)
        self.assertNotIn("cloudformation:DeleteStack", actions)
        self.assertNotIn("-init", json.dumps(statements))

    def test_updates_and_passrole_are_exact_application_targets(self):
        name = "developer-functions-policy.review.json"
        targets = [generate.arn("lambda", "function:tcss562-sync-" + k) for k in ("load", "query")]
        for action in ("lambda:UpdateFunctionCode", "lambda:UpdateFunctionConfiguration"):
            self.assertEqual(targets, self.statements_for(name, action)[0]["Resource"])
        passes = self.statements_for(name, "iam:PassRole")[0]
        self.assertEqual([f"arn:aws:iam::{generate.ACCOUNT}:role/tcss562-sync-{k}-exec" for k in ("load", "query")], passes["Resource"])
        self.assertEqual("lambda.amazonaws.com", passes["Condition"]["StringEquals"]["iam:PassedToService"])

    def test_url_creation_and_invocation_require_iam(self):
        name = "developer-functions-policy.review.json"
        for action in ("lambda:CreateFunctionUrlConfig", "lambda:InvokeFunctionUrl"):
            self.assertEqual("AWS_IAM", self.statements_for(name, action)[0]["Condition"]["StringEquals"]["lambda:FunctionUrlAuthType"])
        self.assertEqual("true", self.statements_for(name, "lambda:InvokeFunction")[0]["Condition"]["Bool"]["lambda:InvokedViaFunctionUrl"])

    def test_each_policy_fits_managed_policy_limit(self):
        for p in self.root.glob("*policy.review.json"):
            self.assertLessEqual(len(json.dumps(json.loads(p.read_text()), separators=(",", ":"))), 6144, p.name)

    def test_managed_secret_creation_is_administrator_only_without_tag_assumption(self):
        name = "administrator-infrastructure-policy.review.json"
        for action in ("secretsmanager:CreateSecret", "secretsmanager:TagResource"):
            statement = self.statements_for(name, action)[0]
            self.assertEqual(generate.arn("secretsmanager", "secret:rds!cluster-*"), statement["Resource"])
            self.assertEqual({"StringEquals": {"aws:RequestedRegion": "us-east-2"}}, statement["Condition"])
        actions = {a for s in self.read(name)["Statement"] for a in s["Action"]}
        self.assertNotIn("secretsmanager:GetSecretValue", actions)

    def test_admin_describes_network_and_cleanup_stay_scoped(self):
        for name in ("administrator-infrastructure-policy.review.json", "administrator-cleanup-policy.review.json"):
            self.assertEqual(generate.arn("rds", "cluster:tcss562-sync-aurora"),
                self.statements_for(name, "rds:DescribeDBClusters")[0]["Resource"])
            self.assertEqual(generate.arn("ec2", "vpc/vpc-064db30f86f55ef36"),
                self.statements_for(name, "ec2:DescribeVpcAttribute")[0]["Resource"])
        name = "administrator-cleanup-policy.review.json"
        self.assertEqual(generate.arn("rds", "cluster:tcss562-sync-aurora"), self.statements_for(name, "rds:ModifyDBCluster")[0]["Resource"])
        actions = {a for s in self.read(name)["Statement"] for a in s["Action"]}
        self.assertFalse(actions & {"secretsmanager:DeleteSecret", "rds:DeleteDBClusterSnapshot", "ec2:DeleteVpc"})

    def test_every_cli_call_has_explicit_profile_region_and_no_sdk_retries(self):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "{}", "")) as run:
            deploy.aws("rds", "describe-db-clusters")
            args = run.call_args.args[0]
            self.assertEqual("tcss562-dev", args[args.index("--profile") + 1])
            self.assertEqual("us-east-2", args[args.index("--region") + 1])
            self.assertEqual("1", run.call_args.kwargs["env"]["AWS_MAX_ATTEMPTS"])
            self.assertNotIn("--debug", args)

    def test_admin_cli_uses_explicit_profile(self):
        deploy.select_identity(True, "approved-admin", f"arn:aws:iam::{generate.ACCOUNT}:user/project-admin")
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "{}", "")) as run:
            deploy.aws("sts", "get-caller-identity")
            args = run.call_args.args[0]
            self.assertEqual("approved-admin", args[args.index("--profile") + 1])

    def test_admin_rejects_default_developer_root_and_wrong_account(self):
        expected = f"arn:aws:iam::{generate.ACCOUNT}:user/project-admin"
        for profile, arn in [(None, expected), ("default", expected), ("tcss562-dev", expected),
                ("admin", None), ("admin", deploy.EXPECTED), ("admin", f"arn:aws:iam::{generate.ACCOUNT}:root"),
                ("admin", "arn:aws:iam::111111111111:user/project-admin")]:
            with self.subTest(profile=profile, arn=arn), self.assertRaises(deploy.Stop):
                deploy.select_identity(True, profile, arn)

    def test_root_and_wrong_identity_fail_without_fallback(self):
        for arn in (f"arn:aws:iam::{generate.ACCOUNT}:root", f"arn:aws:iam::{generate.ACCOUNT}:user/other"):
            with patch.object(deploy, "aws", return_value={"Arn": arn, "Account": generate.ACCOUNT}) as aws:
                with self.assertRaises(deploy.Stop): deploy.identity()
                self.assertEqual(1, aws.call_count)

    def test_exact_identity_success_requires_matching_account(self):
        with patch.object(deploy, "aws", return_value={"Arn": deploy.EXPECTED, "Account": generate.ACCOUNT}):
            deploy.identity()
        with patch.object(deploy, "aws", return_value={"Arn": deploy.EXPECTED, "Account": "111111111111"}):
            with self.assertRaises(deploy.Stop): deploy.identity()

    def test_identity_first_step_does_not_require_complete_deployment_config(self):
        with patch.object(deploy, "aws", return_value={"Arn": deploy.EXPECTED, "Account": generate.ACCOUNT}) as aws:
            deploy.main(["identity"])
            self.assertEqual([("sts", "get-caller-identity")], [c.args for c in aws.call_args_list])

    def test_all_mutations_preview_without_any_aws_call(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(self.valid_config()))
            for admin, actions in ((True, deploy.ADMIN_ACTIONS), (False, deploy.DEV_ACTIONS)):
                for action in actions & deploy.MUTATIONS:
                    args = [action, "--config", str(path)]
                    if admin: args += ["--admin-profile", "approved-admin", "--expected-admin-arn", f"arn:aws:iam::{generate.ACCOUNT}:user/project-admin"]
                    with self.subTest(action=action), patch.object(deploy, "aws", side_effect=AssertionError("No AWS in preview")):
                        deploy.main(args, admin=admin)

    def test_developer_entry_rejects_administrator_actions(self):
        for action in ("create-infra", "create-foundation", "deploy-init", "grant-init", "initialize", "cleanup-infra"):
            with self.subTest(action=action), patch.object(deploy, "aws", side_effect=AssertionError("No AWS")):
                with self.assertRaises(SystemExit): deploy.main([action, "--execute"])

    def test_write_gates_fail_before_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json";path.write_text(json.dumps(self.valid_config()))
            with patch.object(deploy, "aws", side_effect=AssertionError("No AWS")):
                with self.assertRaises(deploy.Stop): deploy.main(["update-functions", "--config", str(path), "--execute"])

    def test_developer_creation_never_includes_init(self):
        base = {k + "SecretArn": "secret:" + k for k in ("Load", "Query")}
        base.update({k + "RoleArn": "role:" + k for k in ("Load", "Query")})
        infra = {"Host": "private.example", "AppGroupId": "sg-aaa"}
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory);(out / "lambda.zip").write_bytes(b"fixture")
            with patch.object(deploy, "OUT", out), patch.object(deploy, "outputs", side_effect=[base, infra]), patch.object(deploy, "aws", return_value={}) as aws:
                deploy.deploy_functions(self.valid_config())
                names = [c.args[c.args.index("--function-name") + 1] for c in aws.call_args_list if "--function-name" in c.args]
                self.assertEqual({"tcss562-sync-load", "tcss562-sync-query"}, set(names))
                self.assertNotIn("MASTER_SECRET_ARN", str(aws.call_args_list))

    def test_update_uses_revisions_waits_and_stops_after_failure(self):
        base = {k + "SecretArn": "secret:" + k for k in ("Load", "Query")}
        base.update({k + "RoleArn": "role:" + k for k in ("Load", "Query")})
        infra = {"Host": "private.example", "AppGroupId": "sg-aaa"}
        calls = []
        def fake(service, operation, *args):
            calls.append((service, operation, *args))
            if operation == "get-function-configuration":
                kind = "Load" if "tcss562-sync-load" in args else "Query"
                return {"Role": base[kind + "RoleArn"], "LastUpdateStatus": "Successful", "RevisionId": "revision-fixture"}
            return {}
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory);(out / "lambda.zip").write_bytes(b"fixture")
            with patch.object(deploy, "OUT", out), patch.object(deploy, "outputs", side_effect=[base, infra]), patch.object(deploy, "aws", side_effect=fake):
                deploy.deploy_functions(self.valid_config(), update=True)
            updates = [c for c in calls if c[1] in ("update-function-code", "update-function-configuration")]
            self.assertEqual(4, len(updates));self.assertTrue(all("--revision-id" in c for c in updates))
            self.assertEqual(4, sum(c[1] == "wait" for c in calls))
            self.assertFalse(any(c[1] == "create-function" for c in calls))
            calls.clear()
            def fail(service, operation, *args):
                if operation == "update-function-code":
                    calls.append((service, operation));raise deploy.Stop("fixture failure")
                return fake(service, operation, *args)
            with patch.object(deploy, "OUT", out), patch.object(deploy, "outputs", side_effect=[base, infra]), patch.object(deploy, "aws", side_effect=fail):
                with self.assertRaises(deploy.Stop):deploy.deploy_functions(self.valid_config(), update=True)
            self.assertEqual(1, sum(c[1] == "update-function-code" for c in calls))
            self.assertFalse(any(c[1] == "update-function-configuration" for c in calls))

    def test_init_grant_contains_only_actual_master_arn(self):
        arn = generate.arn("secretsmanager", "secret:rds!cluster-fixture-abcdef")
        with tempfile.TemporaryDirectory() as directory, patch.object(deploy, "OUT", Path(directory)), patch.object(deploy, "outputs", return_value={"MasterSecretArn": arn}):
            deploy.init_policy()
            grant = json.loads((Path(directory) / "init-master-secret-policy.json").read_text())["Statement"][0]
            self.assertEqual(arn, grant["Resource"])
            self.assertEqual(["secretsmanager:GetSecretValue"], grant["Action"])
            self.assertEqual(generate.arn("lambda", "function:tcss562-sync-init"), grant["Condition"]["ArnEquals"]["lambda:SourceFunctionArn"])

    def test_execute_checks_identity_before_any_resource_change(self):
        cfg = self.valid_config()
        cfg.update(NetworkReviewed=True, SchemaReviewed=True, EngineVersionConfirmed=True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json";path.write_text(json.dumps(cfg))
            with patch.object(deploy, "aws", return_value={"Arn": f"arn:aws:iam::{generate.ACCOUNT}:root", "Account": generate.ACCOUNT}) as aws:
                with self.assertRaises(deploy.Stop):
                    deploy.main(["update-functions", "--config", str(path), "--execute"])
                self.assertEqual([("sts", "get-caller-identity")], [c.args for c in aws.call_args_list])

    def test_administrator_identity_is_exact_and_never_falls_back(self):
        expected = f"arn:aws:sts::{generate.ACCOUNT}:assumed-role/ApprovedAdmin/approved-session"
        deploy.select_identity(True, "approved-admin", expected)
        with patch.object(deploy, "aws", return_value={"Arn": expected, "Account": generate.ACCOUNT}):
            deploy.identity()
        with patch.object(deploy, "aws", return_value={"Arn": deploy.EXPECTED, "Account": generate.ACCOUNT}) as aws:
            with self.assertRaises(deploy.Stop):deploy.identity()
            self.assertEqual(1, aws.call_count)

    def test_errors_redact_raw_cli_output(self):
        response = subprocess.CompletedProcess([], 1, "sensitive-fixture", "An error occurred (AccessDenied) sensitive-fixture")
        with patch.object(subprocess, "run", return_value=response):
            with self.assertRaises(deploy.Stop) as error: deploy.aws("rds", "describe-db-clusters")
        self.assertIn("AccessDenied", str(error.exception));self.assertNotIn("sensitive-fixture", str(error.exception))


if __name__ == "__main__":
    unittest.main()
