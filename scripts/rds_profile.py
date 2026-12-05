"""RDS profile validation and read-only pre-Prepare gate; no writes or credential reads."""
import hashlib
import json
from pathlib import Path
import re

PROFILE = "rds-mysql-v1"
DATABASE = "tcss562_sync_rds_v1"
HOST_PATTERN = r"tcss562-sync-rds-mysql\.[a-z0-9-]+\.us-east-2\.rds\.amazonaws\.com"
STAGES = {"transform": "transform", "load": "load", "query": "query", "prepare-round": "prepare"}


def require(condition, code):
    if not condition:
        raise ValueError(code)


def load_target(path):
    target = json.loads(Path(path).read_text(encoding="utf-8"))
    require(set(target) == {"profile", "database", "instanceIdentifier", "endpoint", "functions"}, "RDS_TARGET_UNEXPECTED_FIELDS")
    require(target.get("profile") == PROFILE and target.get("database") == DATABASE
            and target.get("instanceIdentifier") == "tcss562-sync-rds-mysql"
            and bool(re.fullmatch(HOST_PATTERN, target.get("endpoint") or "")), "INVALID_RDS_TARGET")
    require(set(target.get("functions", {})) == set(STAGES), "RDS_FUNCTION_SET_MISMATCH")
    for stage, role in STAGES.items():
        item = target["functions"][stage]
        require(set(item) == ({"name", "codeSha256", "url"} if role == "transform" else {"name", "codeSha256", "url", "secretArn"}), "RDS_FUNCTION_UNEXPECTED_FIELDS")
        name = "tcss562-sync-" + ("prepare-round" if role == "prepare" else role)
        require(item.get("name") == name and bool(re.fullmatch(r"[A-Za-z0-9+/]{43}=", item.get("codeSha256") or "")), "INVALID_RDS_FUNCTION_METADATA")
        require(bool(re.fullmatch(r"https://[a-z0-9]+\.lambda-url\.us-east-2\.on\.aws/", item.get("url") or "")), "INVALID_RDS_URL")
        if stage != "transform":
            require(bool(re.fullmatch(r"arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/" + role + r"-[A-Za-z0-9]{6}", item.get("secretArn") or "")), "RDS_SECRET_ROLE_MISMATCH")
    return target


def load_settings(path):
    raw = Path(path).read_bytes()
    value = json.loads(raw)
    require(set(value) == {"status", "joeSettingsMatched", "businessRulesCompatible", "global", "session", "schema"}, "RDS_SETTINGS_UNEXPECTED_FIELDS")
    require(value.get("status") == "APPROVED" and value.get("joeSettingsMatched") is True
            and value.get("businessRulesCompatible") is True, "RDS_SETTINGS_UNCONFIRMED")
    for scope in ("global", "session", "schema"):
        require(isinstance(value.get(scope), dict) and value[scope], "RDS_SETTINGS_MISSING")
        require(all(isinstance(v, str) for v in value[scope].values()), "RDS_SETTINGS_MISSING")
    required = {"global": ["character_set_server", "collation_server", "sql_mode", "time_zone", "system_time_zone", "lower_case_table_names", "default_storage_engine"],
                "session": ["character_set_client", "character_set_connection", "collation_connection", "sql_mode", "time_zone"],
                "schema": ["character_set", "collation"]}
    allowed = {"global": set(required["global"]) | {"max_connections", "max_allowed_packet", "innodb_dedicated_server", "innodb_buffer_pool_size", "innodb_redo_log_capacity", "innodb_flush_log_at_trx_commit", "sync_binlog", "require_secure_transport", "tls_version", "binlog_format", "transaction_isolation"},
               "session": set(required["session"]) | {"character_set_results", "transaction_isolation"}, "schema": set(required["schema"])}
    for scope, names in required.items():
        require(set(value[scope]) <= allowed[scope], "RDS_SETTINGS_UNEXPECTED_FIELDS")
        require(all(name in value[scope] for name in names), "RDS_SETTINGS_MISSING")
    require(value["global"]["default_storage_engine"].lower() == "innodb"
            and all("NO_BACKSLASH_ESCAPES" not in [mode.strip().upper() for mode in value[s]["sql_mode"].split(",")] for s in ("global", "session")), "RDS_SQL_SEMANTICS_CONFLICT")
    return {"sha256": hashlib.sha256(raw).hexdigest(), "approvedSettings": value}


def inspect(target, endpoints, aws):
    """aws is the existing explicit-profile read helper, injectable for offline tests."""
    db = aws(["rds", "describe-db-instances", "--db-instance-identifier", target["instanceIdentifier"], "--query",
              "DBInstances[0].{Engine:Engine,Version:EngineVersion,Class:DBInstanceClass,MultiAZ:MultiAZ,Storage:StorageType,GiB:AllocatedStorage,Iops:Iops,Throughput:StorageThroughput,MaxGiB:MaxAllocatedStorage,Status:DBInstanceStatus,Endpoint:Endpoint.Address,Port:Endpoint.Port,Public:PubliclyAccessible,Encrypted:StorageEncrypted,Pending:PendingModifiedValues,ParameterGroups:DBParameterGroups}"])
    expected = {"Engine": "mysql", "Version": "8.4.11", "Class": "db.m7g.xlarge", "MultiAZ": False,
                "Storage": "gp3", "GiB": 20, "Iops": 3000, "Throughput": 125, "Status": "available",
                "Endpoint": target["endpoint"], "Port": 3306, "Public": False, "Encrypted": True}
    require(isinstance(db, dict) and all(db.get(k) == v for k, v in expected.items()), "RDS_INSTANCE_PROFILE_MISMATCH")
    require(db.get("MaxGiB") in (None, 0, 20) and not db.get("Pending")
            and db.get("ParameterGroups") and all(p.get("ParameterApplyStatus") == "in-sync" for p in db["ParameterGroups"]), "RDS_PENDING_OR_AUTOSCALING_MISMATCH")
    checked = {}
    for stage, role in STAGES.items():
        item = target["functions"][stage]
        require(endpoints[stage]["url"] == item["url"], "RDS_ENDPOINT_SELECTION_MISMATCH")
        projection = "{Code:CodeSha256,Revision:RevisionId,State:State,Update:LastUpdateStatus,Handler:Handler,Config:Environment.Variables.{Profile:TLQ_DB_PROFILE,Role:TLQ_DB_ROLE,Host:DB_HOST,Port:DB_PORT,ExpectedHost:TLQ_RDS_EXPECTED_HOST,Database:DB_NAME,Table:DB_TABLE,Secret:DB_SECRET_ARN,Region:DB_SECRET_REGION,TLS:DB_SSL_MODE}}"
        state = aws(["lambda", "get-function-configuration", "--function-name", item["name"], "--query", projection])
        handler = {"prepare": "RoundPrepareUrlHandler", "load": "LoadUrlHandler", "query": "QueryUrlHandler", "transform": "TransformUrlHandler"}[role]
        require(state.get("Code") == item["codeSha256"] and state.get("State") == "Active"
                and state.get("Update") == "Successful" and state.get("Handler") == "edu.uw.tcss562.tlq." + handler + "::handleRequest", "RDS_FUNCTION_CODE_OR_STATE_MISMATCH")
        if role != "transform":
            env = {"Profile": PROFILE, "Role": role, "Host": target["endpoint"], "ExpectedHost": target["endpoint"],
                   "Port": "3306", "Database": DATABASE, "Table": "payments_raw", "Secret": item["secretArn"], "Region": "us-east-2", "TLS": "VERIFY_IDENTITY"}
            require(state.get("Config") == env, "RDS_MIXED_FUNCTION_TARGET")
        url = aws(["lambda", "get-function-url-config", "--function-name", item["name"], "--query",
                   "{Arn:FunctionArn,URL:FunctionUrl,Auth:AuthType,Mode:InvokeMode}"])
        require(url == {"Arn": "arn:aws:lambda:us-east-2:803964124311:function:" + item["name"], "URL": item["url"], "Auth": "AWS_IAM", "Mode": "BUFFERED"}, "RDS_URL_BINDING_MISMATCH")
        checked[stage] = {"codeSha256": state["Code"], "revisionId": state["Revision"], "function": item["name"]}
    return {"status": "PASSED", "platform": "RDS_MYSQL_COMMUNITY", "instance": db, "functions": checked}
