"""Local helper for Bash orchestration; stdlib only, credentials stay in memory."""
import argparse
import base64
import csv
import datetime as dt
import hashlib
import hmac
import http.client
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid


# Keep importlib-loaded local test harnesses and frozen client snapshots compatible.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rds_profile


class Failure(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def require(condition, code):
    if not condition:
        raise Failure(code)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "DUPLICATE_JSON_KEY")
        obj[key] = value
    return obj


def decode_json(data):
    try:
        return json.loads(data, object_pairs_hook=unique_object,
                          parse_constant=lambda _: (_ for _ in ()).throw(Failure("INVALID_JSON_NUMBER")))
    except (ValueError, UnicodeError):
        raise Failure("INVALID_JSON") from None


def write_json(path, obj):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def read_config(directory):
    return decode_json((directory / "run.json").read_bytes())


def event(directory, obj):
    with (directory / "metrics.jsonl").open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(obj, ensure_ascii=False) + "\n")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def begin(directory, stage, batch=None):
    result = {"stage": stage, "batchIndex": batch, "phase": "STARTED", "startedAt": now(),
              "stepId": str(uuid.uuid4()), "httpStatus": None}
    event(directory, result)
    return result, time.perf_counter_ns()


def end(directory, result, start, error=None):
    result.update(phase="FINISHED", status="FAILED" if error else "PASSED", finishedAt=now(),
                  elapsedMs=round((time.perf_counter_ns() - start) / 1e6, 3))
    if error:
        result["error"] = error
    event(directory, result)
    if result["stage"] in ("transform", "load", "query"):
        keys = ("runId", "stage", "batchIndex", "batchId", "stepId", "status", "httpStatus",
                "timingStatus", "queryName", "handlerEntryEpochMs", "handlerProcessingMs", "transformCompletedEpochMs",
                "loadHandlerEntryEpochMs", "handoffLatencyMs", "negativeHandoffLatency", "error")
        timing = {key: result[key] for key in keys if key in result}
        timing["runId"] = read_config(directory)["runId"]
        with (directory / "timing.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(timing) + "\n")
    print(f"{result['status']} {result['stage']} batch={result['batchIndex']} "
          f"http={result.get('httpStatus')} ms={result['elapsedMs']}", flush=True)



def statistics(values):
    return {"sampleCount": len(values), "min": min(values) if values else None,
            "max": max(values) if values else None,
            "avg": sum(values) / len(values) if values else None}


def capture_timing(result, headers, run_id, batch_index, sent_t1=None):
    result["timingStatus"] = "UNAVAILABLE"
    if headers.get("x-tlq-timing-version") is None:
        return
    require(headers.get("x-tlq-timing-version") == "1", "UNSUPPORTED_TIMING_VERSION")
    def integer(name, signed=False):
        text = headers.get(name, "")
        require(bool(re.fullmatch(r"-?[0-9]{1,16}" if signed else r"[0-9]{1,16}", text)), "INVALID_TIMING_RESPONSE")
        return int(text)
    entry = integer("x-tlq-handler-entry-epoch-ms")
    duration = headers.get("x-tlq-handler-processing-ms", "")
    require(bool(re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", duration)), "INVALID_TIMING_RESPONSE")
    require(math.isfinite(float(duration)), "INVALID_TIMING_RESPONSE")
    result.update(handlerEntryEpochMs=entry, handlerProcessingMs=float(duration), timingStatus="INVALID")
    if result["stage"] in ("transform", "load"):
        require(headers.get("x-tlq-run-id") == run_id
                and headers.get("x-tlq-batch-id") == f"batch-{batch_index:06d}", "TIMING_ID_MISMATCH")
        result.update(runId=run_id, batchId=f"batch-{batch_index:06d}")
    if result["stage"] == "transform" and result.get("httpStatus") == 200:
        result["transformCompletedEpochMs"] = integer("x-tlq-transform-completed-epoch-ms")
    if result["stage"] == "load":
        if sent_t1 is None:
            result["timingStatus"] = "MISSING_TRANSFORM_T1"
        else:
            t1 = integer("x-tlq-transform-completed-epoch-ms")
            latency = integer("x-tlq-handoff-latency-ms", signed=True)
            require(str(t1) == sent_t1 and latency == entry - t1, "HANDOFF_TIMING_MISMATCH")
            result.update(transformCompletedEpochMs=t1, loadHandlerEntryEpochMs=entry,
                          handoffLatencyMs=latency, negativeHandoffLatency=latency < 0)

    if result["timingStatus"] != "MISSING_TRANSFORM_T1":
        result["timingStatus"] = "AVAILABLE"


def validate_url(url, auth, region):
    try:
        parts = urllib.parse.urlsplit(url)
        require(parts.hostname and not parts.username and not parts.password and not parts.query and not parts.fragment,
                "INVALID_ENDPOINT")
        _ = parts.port
        if auth == "none":
            try:
                loopback = ipaddress.ip_address(parts.hostname).is_loopback
            except ValueError:
                loopback = parts.hostname == "localhost"
            require(loopback and parts.scheme == "http", "UNSIGNED_MODE_REQUIRES_LOOPBACK_HTTP")
        else:
            require(parts.scheme == "https" and region and
                    re.fullmatch(r"[a-z0-9]+\.lambda-url\." + re.escape(region) + r"\.on\.aws", parts.hostname),
                    "IAM_REQUIRES_REGIONAL_FUNCTION_URL")
        return parts
    except ValueError:
        raise Failure("INVALID_ENDPOINT") from None


def validate_query(query):
    require(isinstance(query, dict) and set(query) <= {"filters", "groupBy", "metrics"}, "INVALID_QUERY_CONFIG")
    filters = query.get("filters", {})
    groups = query.get("groupBy", [])
    metrics = query.get("metrics", ["count", "sum", "avg"])
    require(isinstance(filters, dict) and set(filters) <= {"state", "year"}
            and all(isinstance(value, str) for value in filters.values()), "INVALID_QUERY_FILTERS")
    require(isinstance(groups, list) and all(isinstance(value, str) and value in ("state", "year") for value in groups)
            and len(set(groups)) == len(groups), "INVALID_QUERY_GROUPS")
    require(isinstance(metrics, list) and metrics and all(isinstance(value, str) and value in ("count", "sum", "avg") for value in metrics)
            and len(set(metrics)) == len(metrics), "INVALID_QUERY_METRICS")


def clean_aws_environment():
    environment = os.environ.copy()
    for key in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_SECURITY_TOKEN",
                "AWS_PROFILE", "AWS_DEFAULT_PROFILE", "AWS_ROLE_ARN", "AWS_WEB_IDENTITY_TOKEN_FILE"):
        environment.pop(key, None)
    return environment


def aws_json(profile, region, arguments, sensitive=False):
    require(profile and region, "EXPLICIT_PROFILE_AND_REGION_REQUIRED")
    executable = os.environ.get("TLQ_AWS", "aws")
    try:
        result = subprocess.run([executable, *arguments, "--profile", profile, "--region", region,
                                 "--output", "json", "--no-cli-pager"], capture_output=True,
                                env=clean_aws_environment(), timeout=60)
        require(result.returncode == 0, "CREDENTIAL_PROVIDER_FAILED" if sensitive else "IDENTITY_CHECK_FAILED")
        return decode_json(result.stdout)
    except (OSError, subprocess.TimeoutExpired):
        raise Failure("CREDENTIAL_PROVIDER_UNAVAILABLE" if sensitive else "IDENTITY_CHECK_UNAVAILABLE") from None


def temporary_credentials(profile, region, expected_arn=None):
    identity = aws_json(profile, region, ["sts", "get-caller-identity"])
    arn = identity.get("Arn", "")
    require(isinstance(arn, str) and re.fullmatch(r"arn:aws:(?:iam|sts)::[0-9]{12}:(?:user|assumed-role)/.+", arn),
            "NON_ROOT_DEVELOPMENT_IDENTITY_REQUIRED")
    if expected_arn is not None:
        require(identity.get("Arn") == expected_arn and identity.get("Account") == "803964124311", "EXACT_OHIO_IDENTITY_REQUIRED")
    credentials = aws_json(profile, region, ["configure", "export-credentials", "--format", "process"], sensitive=True)
    require(all(isinstance(credentials.get(name), str) and credentials[name]
                for name in ("AccessKeyId", "SecretAccessKey", "SessionToken")), "TEMPORARY_CREDENTIALS_REQUIRED")
    return credentials


def signed_headers(url, body, content_type, run_id, region, credentials, timestamp=None, source=None, timing_headers=None):
    parts = urllib.parse.urlsplit(url)
    timestamp = timestamp or dt.datetime.now(dt.timezone.utc)
    date = timestamp.strftime("%Y%m%d")
    amz_date = timestamp.strftime("%Y%m%dT%H%M%SZ")
    digest = hashlib.sha256(body).hexdigest()
    headers = {"content-type": content_type, "host": parts.netloc, "x-tlq-run-id": run_id,
               "x-amz-date": amz_date, "x-amz-content-sha256": digest,
               "x-amz-security-token": credentials["SessionToken"]}
    if source is not None:
        headers["x-tlq-source-object-key-base64"] = base64.b64encode(source.encode("utf-8")).decode("ascii")
    headers.update(timing_headers or {})
    names = ";".join(sorted(headers))
    canonical_headers = "".join(name + ":" + headers[name].strip() + "\n" for name in sorted(headers))
    canonical = "POST\n" + (parts.path or "/") + "\n\n" + canonical_headers + "\n" + names + "\n" + digest
    scope = date + "/" + region + "/lambda/aws4_request"
    string_to_sign = "AWS4-HMAC-SHA256\n" + amz_date + "\n" + scope + "\n" + hashlib.sha256(canonical.encode()).hexdigest()
    def sign(key, text):
        return hmac.new(key, text.encode(), hashlib.sha256).digest()
    key = sign(sign(sign(sign(("AWS4" + credentials["SecretAccessKey"]).encode(), date), region), "lambda"), "aws4_request")
    signature = hmac.new(key, string_to_sign.encode(), hashlib.sha256).hexdigest()
    headers["authorization"] = "AWS4-HMAC-SHA256 Credential=" + credentials["AccessKeyId"] + "/" + scope + ", SignedHeaders=" + names + ", Signature=" + signature
    return headers


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, new_url):
        return None


def prepare(args, directory):
    result, start = begin(directory, "prepare")
    try:
        require(args.auth in ("none", "aws-iam"), "INVALID_AUTH_MODE")
        require(args.batch_size.isdecimal() and 0 < int(args.batch_size) <= 2_147_483_647, "INVALID_BATCH_SIZE")
        require(args.timeout.isdecimal() and 0 < int(args.timeout) <= 3600, "INVALID_TIMEOUT")
        require(args.csv and Path(args.csv).is_file(), "CSV_NOT_FOUND")
        require(Path(args.jar).is_file(), "JAR_NOT_FOUND")
        endpoints = {}
        for stage in ("transform", "load", "query"):
            url, region = getattr(args, stage + "_url"), getattr(args, stage + "_region")
            validate_url(url, args.auth, region)
            endpoints[stage] = {"url": url, "region": region}
        require(args.auth == "none" or args.profile, "EXPLICIT_PROFILE_REQUIRED")
        require(not getattr(args, "round_mode", False) or not args.query_file, "ROUND_QUERIES_ARE_FIXED")
        query = decode_json(Path(args.query_file).read_bytes()) if args.query_file else {"metrics": ["count", "sum", "avg"]}
        validate_query(query)
        write_json(directory / "query-request.json", query)
        config = read_config(directory)
        config.update(csv=str(Path(args.csv).resolve()), jar=str(Path(args.jar).resolve()), java=args.java,
                      batchSize=int(args.batch_size), timeoutSeconds=int(args.timeout), auth=args.auth,
                      profile=args.profile, endpoints=endpoints)
        database_profile = getattr(args, "database_profile", "aurora-v2")
        require(database_profile in ("aurora-v2", rds_profile.PROFILE), "INVALID_DATABASE_PROFILE")
        require(database_profile == "aurora-v2" or getattr(args, "round_mode", False), "RDS_REQUIRES_ROUND_MODE")
        if getattr(args, "round_mode", False):
            prepare_url = getattr(args, "prepare_url", "")
            http_preparation = bool(prepare_url)
            cloud = http_preparation and args.auth == "aws-iam"
            if cloud:
                require(args.auth == "aws-iam" and args.profile == "tcss562-dev", "OHIO_PROFILE_AND_IAM_REQUIRED")
                require(getattr(args, "prepare_region", "") == "us-east-2"
                        and all(item["region"] == "us-east-2" for item in endpoints.values()), "OHIO_REGIONS_REQUIRED")
                validate_url(prepare_url, args.auth, "us-east-2")

            else:
                require(args.auth == "none", "LOCAL_ROUND_REQUIRES_LOOPBACK_ONLY")
            if http_preparation:
                validate_url(prepare_url, args.auth, "us-east-2" if cloud else "")
                endpoints["prepare-round"] = {"url": prepare_url, "region": "us-east-2" if cloud else ""}
                write_json(directory / "prepare-round-request.json", {"operation": "prepare", "acknowledgeDdlAutoCommit": True})
            config.update(roundMode=True, cloudRoundMode=cloud, httpPreparation=http_preparation,
                          rulesVersion="teammate-payment-aggregates-v1")
            config["databaseProfile"] = database_profile
            if database_profile == rds_profile.PROFILE:
                require(cloud and int(args.batch_size) == 200, "RDS_REQUIRES_OHIO_IAM_AND_BATCH_200")
                target = rds_profile.load_target(args.rds_target_file)
                settings = rds_profile.load_settings(args.rds_settings_file)
                (directory / "rds-target.json").write_bytes(Path(args.rds_target_file).read_bytes())
                (directory / "rds-settings.json").write_bytes(Path(args.rds_settings_file).read_bytes())
                config.update(rdsTarget=target, rdsSettings=settings,
                              rdsTargetSha256=hashlib.sha256(Path(args.rds_target_file).read_bytes()).hexdigest(),
                              expectedDatabase=rds_profile.DATABASE, experimentPlatform="RDS_MYSQL_COMMUNITY")
            for label, groups in (("overall", []), ("state", ["state"]), ("hospital", ["hospital"])):
                write_json(directory / ("query-" + label + "-request.json"), {"groupBy": groups, "metrics": ["count", "sum"]})
        write_json(directory / "run.json", config)
        end(directory, result, start)
    except Exception as failure:
        end(directory, result, start, failure.code if isinstance(failure, Failure) else "PREPARE_FAILED")
        raise Failure("PREPARE_FAILED") from None


def batch(directory):
    result, start = begin(directory, "batch")
    try:
        config = read_config(directory)
        completed = subprocess.run([config["java"], "-cp", config["jar"], "edu.uw.tcss562.tlq.BatchMain",
                                    config["csv"], str(directory / "batches"), str(config["batchSize"])],
                                   capture_output=True)
        require(completed.returncode == 0, "CSV_BATCHER_FAILED")
        manifest = decode_json((directory / "batches/manifest.json").read_bytes())
        next_record, lines = 1, []
        with Path(config["csv"]).open(encoding="utf-8", newline="") as stream:
            source = csv.reader(stream, strict=True)
            header = next(source)
            for index, item in enumerate(manifest["batches"], 1):
                count = item["recordCount"]
                require(item["index"] == index and item["firstRecord"] == next_record
                        and type(count) is int and 0 < count <= config["batchSize"]
                        and item["lastRecord"] == next_record + count - 1, "INVALID_BATCH_MANIFEST")
                require(item["csvFile"] == f"batch-{index:06d}.csv" and item["jsonFile"] == f"batch-{index:06d}.json",
                        "INVALID_BATCH_FILENAME")
                with (directory / "batches" / item["csvFile"]).open(encoding="utf-8", newline="") as batch_stream:
                    split_rows = csv.reader(batch_stream, strict=True)
                    require(next(split_rows) == header, "BATCH_HEADER_MISMATCH")
                    actual_count = 0
                    for row in split_rows:
                        require(row == next(source), "BATCH_SOURCE_RECORD_MISMATCH")
                        actual_count += 1
                    require(actual_count == count, "BATCH_RECORD_COUNT_MISMATCH")
                lines.append(f"{index}\t{count}\t{item['csvFile']}\t{item['jsonFile']}\n")
                next_record += count
            require(next(source, None) is None and manifest["totalRecords"] == next_record - 1, "BATCH_TOTAL_MISMATCH")
        # Git Bash read preserves a native Windows CR at the last TSV field.
        (directory / "batches.tsv").write_text("".join(lines), encoding="utf-8", newline="\n")
        result.update(recordCount=manifest["totalRecords"], batchCount=len(lines))
        end(directory, result, start)
    except Exception as failure:
        end(directory, result, start, failure.code if isinstance(failure, Failure) else "BATCH_FAILED")
        raise Failure("BATCH_FAILED") from None


def finished_metrics(directory):
    if not (directory / "metrics.jsonl").exists():
        return []
    return [decode_json(line) for line in (directory / "metrics.jsonl").read_text(encoding="utf-8").splitlines()
            if line.strip()]


def ensure_loads_complete(directory):
    manifest = decode_json((directory / "batches/manifest.json").read_bytes())
    loads = [item for item in finished_metrics(directory) if item["stage"] == "load" and item["phase"] == "FINISHED"]
    require(len(loads) == len(manifest["batches"]), "QUERY_BEFORE_ALL_LOADS")
    for load, batch_item in zip(loads, manifest["batches"]):
        require(load["status"] == "PASSED" and load["batchIndex"] == batch_item["index"]
                and load.get("committedRecords") == batch_item["recordCount"], "QUERY_BEFORE_ALL_LOADS")


def request(args, directory):
    result, start = begin(directory, args.stage, args.batch_index)
    stage = args.stage
    result.update(expectedRecords=args.expected_count, requestSent=False)
    if stage in ("transform", "load", "query"):
        result["timingStatus"] = "UNAVAILABLE"
    if stage == "query":
        result["queryName"] = getattr(args, "query_name", "")
    try:
        config = read_config(directory)
        if config.get("roundMode"):
            boundary = "preparation-start" if stage == "prepare-round" else "tlq-start"
            require(config.get("roundBoundary") == boundary, "ROUND_PREPARATION_NOT_COMPLETE")
        if stage == "prepare-round":
            require(config.get("httpPreparation"), "HTTP_PREPARATION_REQUIRED")
            require(not any(item["stage"] == stage and item["stepId"] != result["stepId"]
                            for item in finished_metrics(directory)), "PREPARATION_ALREADY_ATTEMPTED")
        if stage == "prepare-round" and config.get("databaseProfile") == rds_profile.PROFILE:
            # All bindings are checked before the FIRST destructive HTTP request.
            readiness_start = time.perf_counter_ns()
            identity = aws_json(config["profile"], "us-east-2", ["sts", "get-caller-identity"])
            require(identity.get("Account") == "803964124311"
                    and identity.get("Arn") == "arn:aws:iam::803964124311:user/tlq-dev", "EXACT_OHIO_IDENTITY_REQUIRED")
            try:
                readiness = rds_profile.inspect(config["rdsTarget"], config["endpoints"],
                    lambda arguments: aws_json(config["profile"], "us-east-2", arguments))
            except ValueError as failure:
                raise Failure(str(failure)) from None
            write_json(directory / "rds-readiness.json", readiness)
            result["readinessElapsedMs"] = round((time.perf_counter_ns() - readiness_start) / 1e6, 3)
            config["rdsReadinessSha256"] = hashlib.sha256((directory / "rds-readiness.json").read_bytes()).hexdigest()
            write_json(directory / "run.json", config)
        endpoint = config["endpoints"][stage]
        validate_url(endpoint["url"], config["auth"], endpoint["region"])
        if stage == "query":
            ensure_loads_complete(directory)
        body = Path(args.input).read_bytes()
        source = None
        if config.get("roundMode") and stage == "load":
            source = Path(config["csv"]).name + f"#batch-{args.batch_index:06d}"
        timing_headers = {}
        if stage in ("transform", "load"):
            timing_headers["x-tlq-batch-id"] = f"batch-{args.batch_index:06d}"
            result.update(runId=config["runId"], batchId=timing_headers["x-tlq-batch-id"])
        if stage == "load":
            transforms = [item for item in finished_metrics(directory)
                          if item["stage"] == "transform" and item["phase"] == "FINISHED"
                          and item.get("batchIndex") == args.batch_index and item.get("status") == "PASSED"]
            require(len(transforms) == 1, "TRANSFORM_TIMING_CORRELATION_FAILED")
            t1 = transforms[0].get("transformCompletedEpochMs")
            if t1 is not None:
                timing_headers["x-tlq-transform-completed-epoch-ms"] = str(t1)
        limit = 1024 * 1024 if stage in ("transform", "load") else 65536
        if config.get("roundMode"):
            require(len(body) <= limit, "REQUEST_EXCEEDS_HANDLER_BUDGET")
        result["requestBytes"] = len(body)
        content_type = "text/csv" if stage == "transform" else "application/json"
        auth_start = time.perf_counter_ns()
        if config["auth"] == "aws-iam":
            credentials = temporary_credentials(config["profile"], endpoint["region"],
                expected_arn="arn:aws:iam::803964124311:user/tlq-dev" if config.get("cloudRoundMode") else None)
            headers = signed_headers(endpoint["url"], body, content_type, config["runId"], endpoint["region"], credentials, source=source, timing_headers=timing_headers)
            del credentials
        else:
            headers = {"content-type": content_type, "x-tlq-run-id": config["runId"]}
            if source is not None:
                headers["x-tlq-source-object-key-base64"] = base64.b64encode(source.encode("utf-8")).decode("ascii")
        headers.update(timing_headers)
        result["authElapsedMs"] = round((time.perf_counter_ns() - auth_start) / 1e6, 3)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        http_start = time.perf_counter_ns()
        if stage == "prepare-round": result["httpStartPerfNs"] = http_start
        result["requestSent"] = True
        try:
            try:
                response = opener.open(urllib.request.Request(endpoint["url"], data=body, headers=headers, method="POST"),
                                       timeout=config["timeoutSeconds"])
            except urllib.error.HTTPError as http_error:
                response = http_error
            with response:
                result["httpStatus"] = response.code
                response_body = response.read(16 * 1024 * 1024 + 1)
                result["responseBytes"] = len(response_body)
                response_headers = response.headers if stage in ("transform", "load", "query") else None
        finally:
            result["httpElapsedMs"] = round((time.perf_counter_ns() - http_start) / 1e6, 3)
            del headers
        require(len(response_body) <= 16 * 1024 * 1024, "RESPONSE_EXCEEDS_CLIENT_BUDGET")
        output = directory / "responses" / (("query-" + getattr(args, "query_name", "") + ".json" if getattr(args, "query_name", "") else "query.json") if stage == "query" else "preparation.json" if stage == "prepare-round" else f"batch-{args.batch_index:06d}-{stage}.json")
        if stage == "prepare-round":
            output = directory / "responses/preparation.json"
        output.write_bytes(response_body)
        result["responseFile"] = output.relative_to(directory).as_posix()
        # Persist the body first, even if response timing metadata is malformed.
        # Header validation stays outside the original HTTP round-trip boundary.
        if stage in ("transform", "load", "query"):
            capture_timing(result, response_headers, config["runId"], args.batch_index,
                           timing_headers.get("x-tlq-transform-completed-epoch-ms"))
        require(result["httpStatus"] == 200, stage.upper() + "_HTTP_ERROR")
        validation_start = time.perf_counter_ns()
        payload = decode_json(response_body)
        if stage == "prepare-round":
            require(isinstance(payload, dict) and payload.get("status") == "PASSED" and payload.get("stage") == "COMPLETE"
                    and payload.get("runId") == config["runId"] and payload.get("database") == (config.get("expectedDatabase", "tcss562_sync_v2") if config.get("cloudRoundMode") else "tcss562_round_it")
                    and payload.get("rulesVersion") == "teammate-payment-aggregates-v1"
                    and type(payload.get("ddlElapsedMs")) in (int, float) and payload["ddlElapsedMs"] >= 0,
                    "INVALID_PREPARATION_ACKNOWLEDGEMENT")
            require(not (directory / "preparation.json").exists(), "PREPARATION_ALREADY_RECORDED")
            (directory / "preparation.json").write_bytes(response_body)
        elif stage == "transform":
            expected = decode_json(Path(args.expected).read_bytes())
            require(isinstance(payload, list) and len(payload) == args.expected_count, "TRANSFORM_RECORD_COUNT_MISMATCH")
            require(payload == expected, "TRANSFORM_CONTENT_MISMATCH")
            result["recordCount"] = len(payload)
        elif stage == "load":
            require(isinstance(payload, dict) and type(payload.get("committedRecords")) is int, "INVALID_LOAD_ACKNOWLEDGEMENT")
            result["committedRecords"] = payload["committedRecords"]
            require(payload["committedRecords"] == args.expected_count, "LOAD_COMMITTED_COUNT_MISMATCH")
            result.update(recordCount=payload["committedRecords"], commitOutcome="ACKNOWLEDGED")
        else:
            require(isinstance(payload, dict) and payload.get("runId") == config["runId"]
                    and isinstance(payload.get("results"), list), "INVALID_QUERY_RESPONSE")
            query = decode_json(Path(args.input).read_bytes())
            if config.get("roundMode"):
                require(payload.get("rulesVersion") == "teammate-payment-aggregates-v1", "ROUND_QUERY_RULES_MISMATCH")
                groups = query.get("groupBy", [])
                dimension = {"state": "recipientState", "hospital": "teachingHospitalName"}
                rows = payload["results"]
                require(groups or len(rows) == 1, "INVALID_QUERY_RESPONSE")
                for row in rows:
                    require(isinstance(row, dict) and type(row.get("record_count")) is int
                            and row["record_count"] >= 0 and isinstance(row.get("total_amount"), str)
                            and all(dimension[group] in row for group in groups), "INVALID_QUERY_RESPONSE")
                result["matchedRecords"] = sum(row["record_count"] for row in rows)
                total = decode_json((directory / "batches/manifest.json").read_bytes())["totalRecords"]
                require(result["matchedRecords"] == total, "QUERY_TOTAL_RECORD_COUNT_MISMATCH")
                result["queryName"] = args.query_name
                result["groupCount"] = len(rows)
                result["validationElapsedMs"] = round((time.perf_counter_ns() - validation_start) / 1e6, 3)
                end(directory, result, start)
                return
            groups = query.get("groupBy", [])
            metrics = query.get("metrics", ["count", "sum", "avg"])
            for row in payload["results"]:
                require(isinstance(row, dict) and all(key in row for key in groups + metrics), "INVALID_QUERY_RESPONSE")
                if "count" in metrics:
                    require(type(row["count"]) is int and row["count"] >= 0, "INVALID_QUERY_RESPONSE")
                for metric in ("sum", "avg"):
                    if metric in metrics:
                        require(row[metric] is None or isinstance(row[metric], str), "INVALID_QUERY_RESPONSE")
            result["groupCount"] = len(payload["results"])
            if "count" in metrics:
                result["matchedRecords"] = sum(row["count"] for row in payload["results"])
                if not query.get("filters"):
                    total = decode_json((directory / "batches/manifest.json").read_bytes())["totalRecords"]
                    require(result["matchedRecords"] == total, "QUERY_TOTAL_RECORD_COUNT_MISMATCH")
        result["validationElapsedMs"] = round((time.perf_counter_ns() - validation_start) / 1e6, 3)
        end(directory, result, start)
    except Exception as failure:
        code = failure.code if isinstance(failure, Failure) else "HTTP_TRANSPORT_OR_CLIENT_ERROR"
        result["errorType"] = type(failure).__name__
        if stage == "prepare-round":
            result["preparationOutcome"] = "UNKNOWN_STOP_RUN" if result["requestSent"] else "NOT_SENT"
        if stage == "load":
            result["commitOutcome"] = "UNKNOWN_STOP_RUN" if result["requestSent"] else "NOT_SENT"
        end(directory, result, start, code)
        raise Failure(code) from None


def finalize(args, directory):
    config = read_config(directory)
    events = finished_metrics(directory)
    started = {item["stepId"]: item for item in events if item["phase"] == "STARTED"}
    finished = [item for item in events if item["phase"] == "FINISHED"]
    unfinished = [item for key, item in started.items() if key not in {value["stepId"] for value in finished}]
    for item in unfinished:
        if item["stage"] == "load":
            item["commitOutcome"] = "UNKNOWN_STOP_RUN"
    loads = [item for item in finished if item["stage"] == "load" and item["status"] == "PASSED"]
    success = args.exit_code == 0 and not unfinished and all(item["status"] == "PASSED" for item in finished)
    success = success and any(item["stage"] == "query" for item in finished)
    summary = {"runId": config["runId"], "status": "PASSED" if success else "FAILED", "exitCode": args.exit_code,
               "startedAt": config["startedAt"], "finishedAt": now(),
               "totalElapsedMs": round((time.perf_counter_ns() - config["startedPerfNs"]) / 1e6, 3),
               "acknowledgedRecords": sum(item["committedRecords"] for item in loads),
               "successfulLoadBatches": len(loads), "failedSteps": [item for item in finished if item["status"] == "FAILED"],
               "unfinishedSteps": unfinished, "steps": finished,
               "validationScope": "client HTTP orchestration only; cloud end-to-end not established by local tests"}
    if config.get("roundMode"):
        queries = [item.get("queryName") for item in finished if item["stage"] == "query" and item["status"] == "PASSED"]
        success = success and queries == ["overall", "state", "hospital"] and config.get("roundBoundary") == "tlq-end"
        summary["status"] = "PASSED" if success else "FAILED"
        summary["rulesVersion"] = "teammate-payment-aggregates-v1"
        summary["queryScope"] = "FULL_CURRENT_ROUND_TABLE_NO_RUN_ID_FILTER"
        preparation = directory / "preparation.json"
        summary["preparationElapsedMs"] = decode_json(preparation.read_bytes()).get("ddlElapsedMs") if preparation.exists() else None
        summary["tlqElapsedMs"] = config.get("tlqElapsedMs", round((time.perf_counter_ns() - config["tlqStartPerfNs"]) / 1e6, 3) if "tlqStartPerfNs" in config else None)
        summary["totalElapsedMs"] = round((config.get("roundEndPerfNs", time.perf_counter_ns()) - config["roundStartPerfNs"]) / 1e6, 3) if "roundStartPerfNs" in config else None
        if config.get("httpPreparation"):
            prepares = [item for item in finished if item["stage"] == "prepare-round"]
            summary["preparationRequestElapsedMs"] = prepares[0].get("httpElapsedMs") if prepares else None
            summary["timingScope"] = "preparation=server preparation; preparationRequest=HTTP round trip; TLQ=application HTTP stages; total=preparation request through final Query"
        else:
            summary["timingScope"] = "preparation=DDL; TLQ=HTTP stages and orchestration; total=preparation process including interactive wait through final Query"
    manifest = directory / "batches/manifest.json"
    if manifest.exists():
        summary["expectedRecords"] = decode_json(manifest.read_bytes())["totalRecords"]
    if config.get("databaseProfile") == rds_profile.PROFILE:
        prepare_steps = [item for item in finished if item["stage"] == "prepare-round"]
        summary["rdsReadinessElapsedMs"] = prepare_steps[0].get("readinessElapsedMs") if prepare_steps else None
        summary["preparationHttpThroughFinalQueryElapsedMs"] = (
            round((config["roundEndPerfNs"] - prepare_steps[0]["httpStartPerfNs"]) / 1e6, 3)
            if config.get("roundBoundary") == "tlq-end" and prepare_steps and "httpStartPerfNs" in prepare_steps[0] else None)
        summary.update(databaseProfile=rds_profile.PROFILE, experimentPlatform="RDS_MYSQL_COMMUNITY",
                       rdsTargetSha256=config.get("rdsTargetSha256"), rdsReadinessSha256=config.get("rdsReadinessSha256"),
                       rdsSettingsSha256=config.get("rdsSettings", {}).get("sha256"))
    summary["functionProcessingMs"] = {
        stage: statistics([item["handlerProcessingMs"] for item in finished
                           if item["stage"] == stage and item.get("status") == "PASSED"
                           and "handlerProcessingMs" in item])
        for stage in ("transform", "load", "query")}
    summary["handoffLatencyMs"] = statistics([item["handoffLatencyMs"] for item in finished
        if item["stage"] == "load" and item.get("status") == "PASSED" and "handoffLatencyMs" in item])
    summary["timingCoverage"] = {stage: {
        "attempts": sum(item["stage"] == stage for item in finished),
        "measured": sum(item["stage"] == stage and "handlerProcessingMs" in item for item in finished)}
        for stage in ("transform", "load", "query")}
    summary["timingComplete"] = success and all(item.get("timingStatus") == "AVAILABLE"
        for item in finished if item["stage"] in ("transform", "load", "query")) and bool(loads)
    summary["roundPreparationThroughFinalQueryElapsedMs"] = summary["totalElapsedMs"] if config.get("roundBoundary") == "tlq-end" else None
    summary["timingStatisticsScope"] = "Successful measured invocations only; failed/missing samples retained in metrics.jsonl and timing.jsonl"
    write_json(directory / "summary.json", summary)
    config["status"] = summary["status"]
    write_json(directory / "run.json", config)
    print(f"Run {config['runId']}: {summary['status']}; acknowledged={summary['acknowledgedRecords']}; totalMs={summary['totalElapsedMs']}")


def round_clock(args, directory):
    config = read_config(directory)
    require(config.get("roundMode"), "ROUND_MODE_REQUIRED")
    previous = config.get("roundBoundary")
    current = time.perf_counter_ns()
    if args.boundary == "preparation-start":
        require(previous is None, "ROUND_ALREADY_STARTED")
        config["roundStartPerfNs"] = current
    elif args.boundary == "tlq-start":
        require(previous == "preparation-start", "ROUND_STAGE_ORDER")
        preparation = decode_json((directory / "preparation.json").read_bytes())
        require(preparation.get("status") == "PASSED", "ROUND_PREPARATION_FAILED")
        config["tlqStartPerfNs"] = current
    else:
        require(previous == "tlq-start", "ROUND_STAGE_ORDER")
        config["roundEndPerfNs"] = current
        config["tlqElapsedMs"] = round((current - config["tlqStartPerfNs"]) / 1e6, 3)
    config["roundBoundary"] = args.boundary
    write_json(directory / "run.json", config)


def parser():
    root = argparse.ArgumentParser()
    commands = root.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init"); init.add_argument("--output-root", required=True)
    prepare_parser = commands.add_parser("prepare")
    prepare_parser.add_argument("--round-mode", action="store_true")
    prepare_parser.add_argument("--database-profile", choices=("aurora-v2", "rds-mysql-v1"), default="aurora-v2")
    prepare_parser.add_argument("--rds-target-file", default="")
    prepare_parser.add_argument("--rds-settings-file", default="")
    prepare_parser.add_argument("--prepare-url", default="")
    prepare_parser.add_argument("--prepare-region", default="")
    clock_parser = commands.add_parser("round-clock")
    clock_parser.add_argument("--run-dir", required=True)
    clock_parser.add_argument("--boundary", choices=("preparation-start", "tlq-start", "tlq-end"), required=True)
    for name in ("run-dir", "csv", "jar", "java", "query-file", "batch-size", "timeout", "auth", "profile",
                 "transform-url", "load-url", "query-url", "transform-region", "load-region", "query-region"):
        prepare_parser.add_argument("--" + name, required=True)
    batch_parser = commands.add_parser("batch"); batch_parser.add_argument("--run-dir", required=True)
    request_parser = commands.add_parser("request"); request_parser.add_argument("--run-dir", required=True)
    request_parser.add_argument("--stage", choices=("prepare-round", "transform", "load", "query"), required=True)
    request_parser.add_argument("--input", required=True)
    request_parser.add_argument("--query-name", choices=("overall", "state", "hospital"), default="")
    request_parser.add_argument("--expected", default="")
    request_parser.add_argument("--batch-index", type=int)
    request_parser.add_argument("--expected-count", type=int)
    final_parser = commands.add_parser("finalize"); final_parser.add_argument("--run-dir", required=True)
    final_parser.add_argument("--exit-code", type=int, required=True)
    return root


def main():
    args = parser().parse_args()
    try:
        if args.command == "init":
            run_id = "run-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex
            directory = Path(args.output_root).resolve() / run_id
            directory.mkdir(parents=True, exist_ok=False)
            (directory / "responses").mkdir()
            write_json(directory / "run.json", {"runId": run_id, "startedAt": now(), "startedPerfNs": time.perf_counter_ns(), "status": "RUNNING"})
            print(directory.as_posix())
        else:
            directory = Path(args.run_dir)
            if args.command == "round-clock": round_clock(args, directory)
            elif args.command == "prepare": prepare(args, directory)
            elif args.command == "batch": batch(directory)
            elif args.command == "request": request(args, directory)
            else:
                finalize(args, directory)
                if read_config(directory).get("roundMode") and read_config(directory).get("status") != "PASSED":
                    return 1
    except Exception as failure:
        print(f"TLQ stopped: {failure.code if isinstance(failure, Failure) else 'LOCAL_CLIENT_ERROR'}; no automatic retry", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
