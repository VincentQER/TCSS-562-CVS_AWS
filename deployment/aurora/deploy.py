"""Explicit, fail-fast deployment commands. No AWS call occurs for plan/package/static-check."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = REPO / "test-output" / "aurora-deploy"
PROFILE = "tcss562-dev"
REGION = "us-east-2"
ACCOUNT = "803964124311"
PREFIX = "tcss562-sync"
EXPECTED = f"arn:aws:iam::{ACCOUNT}:user/tlq-dev"
ADMIN_ACTIONS = {"identity", "plan", "package", "preflight", "create-foundation", "create-infra",
    "init-policy", "grant-init", "revoke-init", "deploy-init", "initialize", "verify-schema", "verify",
    "remove-init", "cleanup-infra", "cleanup-foundation"}
DEV_ACTIONS = {"identity", "plan", "package", "deploy-functions", "update-functions", "expose-urls", "cleanup-functions"}
MUTATIONS = {"create-foundation", "create-infra", "grant-init", "revoke-init", "deploy-init", "deploy-functions",
    "update-functions", "initialize", "verify-schema", "remove-init", "cleanup-functions", "cleanup-infra",
    "cleanup-foundation", "expose-urls"}
ACTIVE_PROFILE = PROFILE
ACTIVE_EXPECTED = EXPECTED
ACTIVE_ADMIN = False


class Stop(Exception):
    pass


def aws(service, operation, *args, raw=False):
    command = ["aws", service, operation, *args, "--profile", ACTIVE_PROFILE, "--region", REGION, "--no-cli-pager", "--output", "json"]
    # Never inherit debug flags, run through a shell, or print raw CLI responses/errors.
    env = dict(os.environ, AWS_MAX_ATTEMPTS="1", AWS_RETRY_MODE="standard", AWS_CLI_AUTO_PROMPT="off")
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if result.returncode:
        code = re.search(r"An error occurred \(([^)]+)\)", result.stderr)
        safe = code.group(1) if code and re.fullmatch(r"[A-Za-z0-9_.-]+", code.group(1)) else "CLI_FAILED"
        raise Stop(f"{service}:{operation} failed ({safe}); stopped without retry or permission changes")
    if raw:
        return result.stdout
    return json.loads(result.stdout) if result.stdout.strip() else {}


def identity():
    actual = aws("sts", "get-caller-identity")
    if actual.get("Arn") != ACTIVE_EXPECTED or actual.get("Account") != ACCOUNT or actual.get("Arn", "").endswith(":root"):
        raise Stop("Unexpected identity/account; exact approved non-root identity required, no fallback")
    print("Identity verified: " + ACTIVE_EXPECTED + "; profile=" + ACTIVE_PROFILE + "; region=" + REGION)


def select_identity(admin, profile=None, expected=None):
    global ACTIVE_PROFILE, ACTIVE_EXPECTED, ACTIVE_ADMIN
    ACTIVE_ADMIN = admin
    if admin:
        if not profile or profile in ("default", PROFILE) or not expected:
            raise Stop("Administrator requires --admin-profile and --expected-admin-arn; default/developer profiles are forbidden")
        pattern = rf"arn:aws:(?:iam::{ACCOUNT}:user/.+|sts::{ACCOUNT}:assumed-role/.+/.+)"
        if not re.fullmatch(pattern, expected) or expected == EXPECTED:
            raise Stop("Expected administrator ARN must be an explicit same-account non-root user or assumed-role session")
        ACTIVE_PROFILE, ACTIVE_EXPECTED = profile, expected
    else:
        ACTIVE_PROFILE, ACTIVE_EXPECTED = PROFILE, EXPECTED


def config(path):
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    version = value.get("EngineVersion", "")
    if not re.fullmatch(r"[0-9.]+\.mysql_aurora\.[0-9.]+", version):
        raise Stop("EngineVersion must be explicitly configured; no default engine version")
    subnets = value.get("SubnetIds", [])
    if not isinstance(subnets, list) or len(subnets) < 2 or len(set(subnets)) != len(subnets):
        raise Stop("At least two distinct reviewed subnet IDs are required")
    if any(not re.fullmatch(r"subnet-[a-f0-9]+", s) for s in subnets):
        raise Stop("Invalid subnet ID")
    if not re.fullmatch(r"vpc-[a-f0-9]+", value.get("VpcId", "")):
        raise Stop("Invalid VPC ID")
    for name, low, high in [("BackupRetentionDays", 1, 35), ("LambdaMemoryMiB", 128, 10240),
                             ("LambdaTimeoutSeconds", 1, 900), ("ReservedConcurrency", 1, 10)]:
        if type(value.get(name)) is not int or not low <= value[name] <= high:
            raise Stop("Invalid " + name)
    return value


def outputs(stack):
    data = aws("cloudformation", "describe-stacks", "--stack-name", PREFIX + "-" + stack)["Stacks"][0]
    if data["StackStatus"] not in ("CREATE_COMPLETE", "UPDATE_COMPLETE"):
        raise Stop("Stack is not complete: " + stack)
    return {o["OutputKey"]: o["OutputValue"] for o in data.get("Outputs", [])}


def preflight(cfg):
    options = aws("rds", "describe-orderable-db-instance-options", "--engine", "aurora-mysql",
        "--engine-version", cfg["EngineVersion"], "--db-instance-class", "db.t4g.large")["OrderableDBInstanceOptions"]
    if not any(o.get("StorageType") == "aurora" for o in options):
        raise Stop("Selected engine has no db.t4g.large Aurora Standard option")
    subnets = aws("ec2", "describe-subnets", "--subnet-ids", *cfg["SubnetIds"])["Subnets"]
    if len(subnets) != len(cfg["SubnetIds"]) or len({s["AvailabilityZone"] for s in subnets}) < 2:
        raise Stop("Subnets must cover at least two AZs")
    if any(s["VpcId"] != cfg["VpcId"] or s["State"] != "available" or s["AvailableIpAddressCount"] < 16 for s in subnets):
        raise Stop("Subnet VPC/state/free-IP preflight failed")
    for attribute, key in [("enableDnsSupport", "EnableDnsSupport"), ("enableDnsHostnames", "EnableDnsHostnames")]:
        if not aws("ec2", "describe-vpc-attribute", "--vpc-id", cfg["VpcId"], "--attribute", attribute)[key]["Value"]:
            raise Stop("VPC DNS is not enabled")
    # Inventory is saved for human review; fetching it does not prove connectivity.
    for operation in ("describe-route-tables", "describe-network-acls", "describe-security-groups", "describe-vpc-endpoints"):
        data = aws("ec2", operation, "--filters", "Name=vpc-id,Values=" + cfg["VpcId"])
        (OUT / (operation + ".json")).write_text(json.dumps(data, indent=2), encoding="utf-8")
    print("Preflight passed; inspect saved routes/ACLs/endpoints before setting NetworkReviewed=true")


def local_package(ca_bundle):
    jar = REPO / "target" / "client-sync-tlq.jar"
    pem = Path(ca_bundle).resolve()
    if not jar.is_file() or not pem.is_file():
        raise Stop("Build JAR and obtain the reviewed AWS RDS CA bundle first")
    certificates = re.findall(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", pem.read_text(), re.S)
    if not certificates or "PRIVATE KEY" in pem.read_text():
        raise Stop("CA input must contain public certificates only")
    truststore = OUT / "rds-truststore.p12"
    if truststore.exists():
        raise Stop("Truststore already exists; use a fresh reviewed output directory, no overwrite")
    if not os.environ.get("JAVA_HOME"):
        raise Stop("JAVA_HOME must point to the reviewed Java 21 installation")
    java_home = Path(os.environ["JAVA_HOME"])
    keytool = str(java_home / "bin" / ("keytool.exe" if os.name == "nt" else "keytool"))
    # Preserve public HTTPS roots for the SDK, then add the RDS-specific CA roots.
    imported = subprocess.run([keytool, "-importkeystore", "-noprompt",
        "-srckeystore", str(java_home / "lib" / "security" / "cacerts"), "-srcstorepass", "changeit",
        "-destkeystore", str(truststore), "-deststoretype", "PKCS12", "-deststorepass", "changeit"], capture_output=True)
    if imported.returncode:
        raise Stop("Default public CA truststore import failed")
    for i, certificate in enumerate(certificates):
        cert = OUT / f"public-ca-{i}.crt"
        cert.write_text(certificate + "\n", encoding="ascii")
        # This fixed password protects a public CA truststore, not a credential or private key.
        result = subprocess.run([keytool, "-importcert", "-noprompt", "-alias", f"rds-{i}", "-file", str(cert),
            "-keystore", str(truststore), "-storetype", "PKCS12", "-storepass", "changeit"], capture_output=True)
        cert.unlink()
        if result.returncode:
            raise Stop("Public CA truststore import failed")
    package = OUT / "lambda.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as zipped:
        zipped.write(jar, "lib/client-sync-tlq.jar")
        zipped.write(truststore, "rds-truststore.p12")
    if package.stat().st_size > 50 * 1024 * 1024:
        raise Stop("Direct Lambda upload exceeds 50 MiB; no S3 fallback performed")
    print("Package prepared; SHA256=" + hashlib.sha256(package.read_bytes()).hexdigest())


def create_infra(cfg):
    preflight(cfg)
    base = outputs("foundation")
    params = {"EngineVersion": cfg["EngineVersion"], "VpcId": cfg["VpcId"],
        "SubnetIds": ",".join(cfg["SubnetIds"]), "BackupRetentionDays": str(cfg["BackupRetentionDays"]),
        "LoadSecretArn": base["LoadSecretArn"], "QuerySecretArn": base["QuerySecretArn"]}
    path = OUT / "infra-parameters.json"
    path.write_text(json.dumps([{"ParameterKey": k, "ParameterValue": v} for k, v in params.items()]), encoding="utf-8")
    aws("cloudformation", "create-stack", "--stack-name", PREFIX + "-infra", "--disable-rollback",
        "--template-body", "file://" + str(HERE / "infrastructure.template.json"),
        "--parameters", "file://" + str(path), "--tags", "Key=Project,Value=" + PREFIX)
    print("Infrastructure CREATE submitted; use verify/wait command, never blindly resubmit")


def init_policy():
    infra = outputs("infra")
    value = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow",
        "Action": ["secretsmanager:GetSecretValue"], "Resource": infra["MasterSecretArn"],
        "Condition": {"StringEquals": {"aws:RequestedRegion": REGION},
            "ArnEquals": {"lambda:SourceFunctionArn": f"arn:aws:lambda:{REGION}:{ACCOUNT}:function:{PREFIX}-init"}}}]}
    path = OUT / "init-master-secret-policy.json"
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")
    print("Exact-ARN administrator-reviewed init-role policy prepared; NOT applied")


def deploy_functions(cfg, kinds=("Load", "Query"), update=False):
    package = OUT / "lambda.zip"
    if not package.is_file():
        raise Stop("Run local package first")
    base, infra = outputs("foundation"), outputs("infra")
    common = {"DB_HOST": infra["Host"], "DB_NAME": "tcss562_sync_v2", "DB_TABLE": "payments_raw",
        "DB_SSL_MODE": "VERIFY_IDENTITY", "DB_SECRET_CACHE_SECONDS": "300",
        "JAVA_TOOL_OPTIONS": "-Djavax.net.ssl.trustStore=/var/task/rds-truststore.p12 -Djavax.net.ssl.trustStorePassword=changeit"}
    for kind in kinds:
        name = PREFIX + "-" + kind.lower()
        current = None
        if update:
            current = aws("lambda", "get-function-configuration", "--function-name", name)
            if current.get("Role") != base[kind + "RoleArn"] or current.get("LastUpdateStatus") != "Successful":
                raise Stop("Function role/update state differs from reviewed deployment; stopped")
        if not update:
            # Initial creation is separate from explicit updates; never silently overwrite.
            aws("logs", "create-log-group", "--log-group-name", "/aws/lambda/" + name, "--tags", "Project=" + PREFIX)
        aws("logs", "put-retention-policy", "--log-group-name", "/aws/lambda/" + name, "--retention-in-days", "7")
        env = dict(common)
        if kind == "Init":
            env.update({"DB_NAME": "tcss562_sync", "MASTER_SECRET_ARN": infra["MasterSecretArn"], "LOAD_SECRET_ARN": base["LoadSecretArn"],
                        "QUERY_SECRET_ARN": base["QuerySecretArn"]})
        else:
            env["DB_SECRET_ARN"] = base[kind + "SecretArn"]
        handler = "AuroraInitHandler" if kind == "Init" else kind + "UrlHandler"
        settings = ["--function-name", name, "--runtime", "java21",
            "--handler", "edu.uw.tcss562.tlq." + handler + "::handleRequest", "--role", base[kind + "RoleArn"],
            "--memory-size", str(cfg["LambdaMemoryMiB"]),
            "--timeout", str(cfg["LambdaTimeoutSeconds"] if kind != "Init" else 120),
            "--vpc-config", json.dumps({"SubnetIds": cfg["SubnetIds"], "SecurityGroupIds": [infra["AppGroupId"]]}),
            "--environment", json.dumps({"Variables": env})]
        if update:
            aws("lambda", "update-function-code", "--function-name", name,
                "--zip-file", "fileb://" + str(package), "--revision-id", current["RevisionId"])
            aws("lambda", "wait", "function-updated-v2", "--function-name", name)
            current = aws("lambda", "get-function-configuration", "--function-name", name)
            aws("lambda", "update-function-configuration", *settings, "--revision-id", current["RevisionId"])
            aws("lambda", "wait", "function-updated-v2", "--function-name", name)
        else:
            aws("lambda", "create-function", *settings, "--zip-file", "fileb://" + str(package), "--tags", "Project=" + PREFIX)
            aws("lambda", "wait", "function-active-v2", "--function-name", name)
        aws("lambda", "put-function-concurrency", "--function-name", name,
            "--reserved-concurrent-executions", str(cfg["ReservedConcurrency"] if kind != "Init" else 1))
    print("Function stage completed; explicit updates do not change URL authentication; no automatic rollback or retry")


def initialize():
    target = OUT / "initialization-result.json"
    if target.exists():
        raise Stop("Initialization result exists; review it, never automatically retry DDL")
    metadata = aws("lambda", "invoke", "--function-name", PREFIX + "-init", "--invocation-type", "RequestResponse",
        "--cli-binary-format", "raw-in-base64-out", "--payload",
        '{"operation":"initialize","acknowledgeDdlAutoCommit":true}', str(target))
    if metadata.get("FunctionError"):
        raise Stop("Initializer runtime failure; inspect sanitized result, no automatic retry")
    result = json.loads(target.read_text(encoding="utf-8"))
    if result.get("status") != "INITIALIZED":
        raise Stop("Initialization did not complete; inspect fixed stage and partial-DDL flag, no retry")
    print("INITIALIZED; independent SQL verification and removal of temporary admin access are still required")


def verify_schema():
    target = OUT / "schema-verification-result.json"
    metadata = aws("lambda", "invoke", "--function-name", PREFIX + "-init", "--invocation-type", "RequestResponse",
        "--cli-binary-format", "raw-in-base64-out", "--payload", '{"operation":"verify"}', str(target))
    result = json.loads(target.read_text(encoding="utf-8"))
    if metadata.get("FunctionError") or result.get("status") != "VERIFIED":
        raise Stop("Application SQL/TLS verification failed; no automatic retry")
    print("VERIFIED: both application credentials connected with TLS and passed schema/SELECT checks; no data modified")


def expose_urls():
    result_path = OUT / "initialization-result.json"
    if not result_path.exists() or json.loads(result_path.read_text(encoding="utf-8")).get("status") != "INITIALIZED":
        raise Stop("Initialization success evidence is required before creating URLs")
    verified = OUT / "schema-verification-result.json"
    if not verified.exists() or json.loads(verified.read_text(encoding="utf-8")).get("status") != "VERIFIED":
        raise Stop("Application SQL/TLS verification evidence is required before creating URLs")
    for kind in ("load", "query"):
        aws("lambda", "create-function-url-config", "--function-name", PREFIX + "-" + kind,
            "--auth-type", "AWS_IAM", "--invoke-mode", "BUFFERED")
    print("IAM-only URLs created; no anonymous resource policy was added")


def verify():
    base, infra = outputs("foundation"), outputs("infra")
    cluster = aws("rds", "describe-db-clusters", "--db-cluster-identifier", infra["ClusterId"])["DBClusters"][0]
    instance = aws("rds", "describe-db-instances", "--db-instance-identifier", infra["WriterId"])["DBInstances"][0]
    if len(cluster["DBClusterMembers"]) != 1 or not cluster["DBClusterMembers"][0]["IsClusterWriter"]:
        raise Stop("Unexpected writer/reader topology")
    if instance["PubliclyAccessible"] or instance["DBInstanceClass"] != "db.t4g.large":
        raise Stop("Unexpected instance accessibility/class")
    if cluster.get("StorageType", "aurora") != "aurora" or not cluster["StorageEncrypted"]:
        raise Stop("Unexpected storage configuration")
    print(json.dumps({"status": cluster["Status"], "engineVersion": cluster["EngineVersion"],
        "singleWriter": True, "publiclyAccessible": False, "storage": "aurora"}))
    print("Control-plane verification only; not SQL, TLS, Secret access, or full TLQ validation")


def remove_functions(kinds):
    for kind in kinds:
        # URL deletion is separated so a missing URL does not mask a function deletion error.
        aws("lambda", "delete-function", "--function-name", PREFIX + "-" + kind)
    print("Functions deleted; retain logs and wait for managed ENIs before infrastructure cleanup")


def main(argv=None, admin=False):
    parser = argparse.ArgumentParser(description="Administrator initialization" if admin else "Developer application deployment")
    parser.add_argument("action", choices=sorted(ADMIN_ACTIONS if admin else DEV_ACTIONS))
    parser.add_argument("--config", default=str(HERE / "config.example.json"))
    parser.add_argument("--ca-bundle")
    parser.add_argument("--execute", action="store_true")
    if admin:
        parser.add_argument("--admin-profile", required=True)
        parser.add_argument("--expected-admin-arn", required=True)
    args = parser.parse_args(argv)
    select_identity(admin, getattr(args, "admin_profile", None), getattr(args, "expected_admin_arn", None))
    if args.action == "identity":
        identity()
        return
    OUT.mkdir(parents=True, exist_ok=True)
    if args.action == "package":
        if not args.ca_bundle:
            raise Stop("--ca-bundle is required")
        local_package(args.ca_bundle)
        return
    cfg = config(args.config)
    preview = {"mode": "administrator" if admin else "developer", "action": args.action,
        "profile": ACTIVE_PROFILE, "expectedIdentity": ACTIVE_EXPECTED, "region": REGION,
        "engine": cfg["EngineVersion"], "writer": "db.t4g.large", "readers": 0, "storage": "aurora",
        "public": False, "functions": [PREFIX + "-" + k for k in (("init",) if admin else ("load", "query"))],
        "execute": args.execute, "networkReviewed": cfg.get("NetworkReviewed", False),
        "schemaReviewed": cfg.get("SchemaReviewed", False), "engineReviewed": cfg.get("EngineVersionConfirmed", False)}
    effects = {
        "create-foundation": "Create foundation stack: three execution roles and two generated application secrets",
        "create-infra": "Create private Aurora writer, cluster, subnet group, project security groups and Secrets endpoint",
        "deploy-init": "Create only Init, its log group and concurrency; no URL and no master grant",
        "grant-init": "Generate current exact master ARN policy and put InitMasterSecret on Init role only",
        "revoke-init": "Delete only InitMasterSecret inline policy from Init role",
        "initialize": "Invoke existing Init DDL/user creation once; DDL may commit partially",
        "verify-schema": "Invoke Init read-only application SQL/TLS verification; incurs invocation usage",
        "remove-init": "Require named master grant absent, then delete Init; retain its logs",
        "deploy-functions": "Create only Load/Query, their log groups and concurrency; no URLs",
        "update-functions": "Sequentially update only Load/Query code/configuration/concurrency; stop on partial failure",
        "expose-urls": "Create only Load/Query AWS_IAM BUFFERED URLs after current success evidence review",
        "cleanup-functions": "Delete only Load/Query; retain logs",
        "cleanup-infra": "Disable exact cluster deletion protection and delete infra stack; retain final snapshot",
        "cleanup-foundation": "Delete foundation roles after manual ENI review; app secrets retained"}
    preview["effect"] = effects.get(args.action, "No resource mutation by this control-plane action")
    package = OUT / "lambda.zip"
    if args.action in {"deploy-init", "deploy-functions", "update-functions"}:
        preview["packageSha256"] = hashlib.sha256(package.read_bytes()).hexdigest() if package.is_file() else "MISSING"
        preview["memoryMiB"] = cfg["LambdaMemoryMiB"]
        preview["timeoutSeconds"] = 120 if args.action == "deploy-init" else cfg["LambdaTimeoutSeconds"]
        preview["reservedConcurrency"] = 1 if args.action == "deploy-init" else cfg["ReservedConcurrency"]
        preview["subnetIds"] = cfg["SubnetIds"]
    print(json.dumps(preview, indent=2))
    if args.action == "plan" or (args.action in MUTATIONS and not args.execute):
        print("Local preview only; no AWS calls. Add --execute only after reviewing this action.")
        return
    if args.action in MUTATIONS:
        if any(cfg.get(k) is not True for k in ("NetworkReviewed", "SchemaReviewed", "EngineVersionConfirmed")):
            raise Stop("Network/schema/engine review gates must all be true")
    identity()
    if args.action == "preflight": preflight(cfg)
    elif args.action == "create-foundation":
        aws("cloudformation", "create-stack", "--stack-name", PREFIX + "-foundation", "--disable-rollback",
            "--template-body", "file://" + str(HERE / "admin-foundation.template.json"),
            "--capabilities", "CAPABILITY_NAMED_IAM", "--tags", "Key=Project,Value=" + PREFIX)
        aws("cloudformation", "wait", "stack-create-complete", "--stack-name", PREFIX + "-foundation")
    elif args.action == "create-infra":
        create_infra(cfg)
        aws("cloudformation", "wait", "stack-create-complete", "--stack-name", PREFIX + "-infra")
    elif args.action == "init-policy": init_policy()
    elif args.action == "grant-init":
        init_policy()
        aws("iam", "put-role-policy", "--role-name", PREFIX + "-init-exec", "--policy-name", "InitMasterSecret",
            "--policy-document", "file://" + str(OUT / "init-master-secret-policy.json"))
    elif args.action == "revoke-init":
        aws("iam", "delete-role-policy", "--role-name", PREFIX + "-init-exec", "--policy-name", "InitMasterSecret")
    elif args.action == "deploy-init": deploy_functions(cfg, ("Init",))
    elif args.action == "deploy-functions": deploy_functions(cfg)
    elif args.action == "update-functions": deploy_functions(cfg, update=True)
    elif args.action == "initialize": initialize()
    elif args.action == "verify-schema": verify_schema()
    elif args.action == "expose-urls": expose_urls()
    elif args.action == "verify": verify()
    elif args.action == "remove-init":
        policies = aws("iam", "list-role-policies", "--role-name", PREFIX + "-init-exec")
        if "InitMasterSecret" in policies.get("PolicyNames", []):
            raise Stop("Revoke InitMasterSecret before removing Init")
        remove_functions(("init",))
    elif args.action == "cleanup-functions": remove_functions(("load", "query"))
    elif args.action == "cleanup-infra":
        aws("rds", "modify-db-cluster", "--db-cluster-identifier", PREFIX + "-aurora", "--no-deletion-protection", "--apply-immediately")
        aws("cloudformation", "delete-stack", "--stack-name", PREFIX + "-infra")
        aws("cloudformation", "wait", "stack-delete-complete", "--stack-name", PREFIX + "-infra")
        print("Infrastructure removed; verify endpoint/ENI residuals and retained final snapshot charges")
    elif args.action == "cleanup-foundation":
        policies = aws("iam", "list-role-policies", "--role-name", PREFIX + "-init-exec")
        if "InitMasterSecret" in policies.get("PolicyNames", []):
            raise Stop("Revoke temporary master-secret access first")
        aws("cloudformation", "delete-stack", "--stack-name", PREFIX + "-foundation")
        aws("cloudformation", "wait", "stack-delete-complete", "--stack-name", PREFIX + "-foundation")
        print("Foundation removed; app secrets are retained, not deleted. Administrator reviews residuals separately.")


def cli(admin=False):
    try:
        main(admin=admin)
    except (Stop, OSError, ValueError, KeyError) as error:
        print(str(error) if isinstance(error, Stop) else "Local processing failed; no raw details emitted", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    cli()
