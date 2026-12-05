"""Read-only verifier for the exact historical 10K CSV and a future saved timing probe. No AWS/SQL."""
import argparse
import csv
from decimal import Decimal, ROUND_HALF_UP, localcontext
import hashlib
import json
import math
from pathlib import Path
import re
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rds_profile

ROOT = Path(__file__).resolve().parents[1]
CSV_SHA256 = "06827e230333fa29d4a28a254de38871c1199c70025711b8970a6c6fb2003fd0"
ORACLE = ROOT / "test-output/ohio-v2-10k-functional-5b5e1973-3650-4ba2-af09-62f9299cfbca/verification.json"
ORACLE_SHA256 = "537ab71c507a4c76ce9fd11364723ce47a18bf2b9db0ed2fa1f760baff77c3a9"
DIMENSIONS = {"overall": None, "state": "recipientState", "hospital": "teachingHospitalName"}


def require(condition, code):
    if not condition:
        raise ValueError(code)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def groups(rows, dimension):
    result = {}
    for row in rows:
        label = row[dimension] if dimension else ""
        require(label is None or isinstance(label, str), "INVALID_GROUP_LABEL")
        count = row["record_count"]
        require(isinstance(row["total_amount"], str), "INVALID_AMOUNT_TYPE")
        amount = Decimal(row["total_amount"])
        require(label not in result and type(count) is int and count >= 0 and amount.is_finite(), "INVALID_OR_DUPLICATE_GROUP")
        result[label] = (count, amount)
    return result


def source_reference(csv_path):
    require(digest(csv_path) == CSV_SHA256, "WRONG_10K_SOURCE_HASH")
    require(digest(ORACLE) == ORACLE_SHA256, "HISTORICAL_ORACLE_HASH_MISMATCH")
    reference = {name: {} for name in DIMENSIONS}
    with csv_path.open(encoding="utf-8", newline="") as stream, localcontext() as context:
        context.prec = 60
        reader = csv.DictReader(stream)
        require(len(reader.fieldnames) == 75, "INVALID_SOURCE_HEADER")
        for row in reader:
            raw = row["Total_Amount_of_Payment_USDollars"].strip(" ")
            amount = Decimal(raw).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw) else Decimal(0)
            for name, label in (("overall", ""), ("state", row["Recipient_State"]), ("hospital", row["Teaching_Hospital_Name"])):
                count, total = reference[name].get(label, (0, Decimal(0)))
                reference[name][label] = (count + 1, total + amount)
    oracle = read_json(ORACLE)
    require(oracle["status"] == "PASSED" and oracle["stage"] == "COMPLETE", "ORACLE_NOT_PASSED")
    for name in DIMENSIONS:
        require(reference[name] == groups(oracle["expectedResults"][name], "label"), "RECOMPUTED_ORACLE_MISMATCH")
    require(reference["overall"] == {"": (9998, Decimal("1987117.96"))}, "UNEXPECTED_10K_TOTAL")
    require([len(reference[name]) for name in DIMENSIONS] == [1, 51, 5], "UNEXPECTED_10K_GROUPS")
    return reference


def verify_rds_snapshot(directory, summary):
    config = read_json(directory / "run.json")
    require(config.get("databaseProfile") == rds_profile.PROFILE
            and summary.get("experimentPlatform") == "RDS_MYSQL_COMMUNITY", "NOT_AN_RDS_RESULT")
    target = rds_profile.load_target(directory / "rds-target.json")
    settings = rds_profile.load_settings(directory / "rds-settings.json")
    require(target == config.get("rdsTarget") and settings == config.get("rdsSettings"), "RDS_SNAPSHOT_MISMATCH")
    require(digest(directory / "rds-target.json") == config.get("rdsTargetSha256") == summary.get("rdsTargetSha256")
            and digest(directory / "rds-readiness.json") == config.get("rdsReadinessSha256") == summary.get("rdsReadinessSha256")
            and settings["sha256"] == summary.get("rdsSettingsSha256"), "RDS_PROVENANCE_HASH_MISMATCH")
    ready = read_json(directory / "rds-readiness.json")
    require(ready.get("status") == "PASSED" and ready.get("platform") == "RDS_MYSQL_COMMUNITY", "RDS_READINESS_NOT_PASSED")
    expected = {"Engine": "mysql", "Version": "8.4.11", "Class": "db.m7g.xlarge", "MultiAZ": False,
                "Storage": "gp3", "GiB": 20, "Iops": 3000, "Throughput": 125, "Status": "available",
                "Endpoint": target["endpoint"], "Port": 3306, "Public": False, "Encrypted": True}
    require(all(ready.get("instance", {}).get(k) == v for k, v in expected.items()), "RDS_INSTANCE_PROFILE_MISMATCH")
    require(set(ready.get("functions", {})) == set(rds_profile.STAGES)
            and all(ready["functions"][stage].get("codeSha256") == item["codeSha256"]
                    and ready["functions"][stage].get("function") == item["name"]
                    and ready["functions"][stage].get("revisionId") for stage, item in target["functions"].items()), "RDS_FUNCTION_PROVENANCE_MISMATCH")
    return {"platform": "RDS_MYSQL_COMMUNITY", "engineVersion": "8.4.11", "instanceClass": "db.m7g.xlarge",
            "storage": "20_GiB_gp3_3000_IOPS_125_MiBps", "readinessSha256": digest(directory / "rds-readiness.json")}


def verify_statistics(actual, values):
    require(actual.get("sampleCount") == len(values) and actual.get("min") == min(values)
            and actual.get("max") == max(values) and math.isclose(actual.get("avg", float("nan")), sum(values) / len(values), abs_tol=1e-9, rel_tol=1e-12), "TIMING_STATISTICS_MISMATCH")


def verify_run(directory, reference, require_rds=False):
    summary = read_json(directory / "summary.json")
    config = read_json(directory / "run.json")
    rds_provenance = verify_rds_snapshot(directory, summary) if require_rds or config.get("databaseProfile") == rds_profile.PROFILE else None
    manifest = read_json(directory / "batches/manifest.json")
    require(summary["status"] == "PASSED" and summary["timingComplete"] is True
            and not summary["failedSteps"] and not summary["unfinishedSteps"], "RUN_OR_TIMING_INCOMPLETE")
    require(summary["acknowledgedRecords"] == 9998 and summary["successfulLoadBatches"] == 50
            and config["batchSize"] == 200 and manifest["totalRecords"] == 9998
            and [item["recordCount"] for item in manifest["batches"]] == [200] * 49 + [198], "WRONG_BATCH_CONTRACT")
    run_id = summary["runId"]
    require(config["runId"] == run_id, "RUN_ID_MISMATCH")
    steps = [item for item in summary["steps"] if item["stage"] in ("prepare-round", "transform", "load", "query")]
    require([item["stage"] for item in steps] == ["prepare-round"] + ["transform", "load"] * 50 + ["query"] * 3
            and all(item["status"] == "PASSED" for item in steps), "STAGE_ORDER_MISMATCH")
    require([item["queryName"] for item in steps if item["stage"] == "query"] == list(DIMENSIONS), "QUERY_ORDER_MISMATCH")
    timing = [json.loads(line) for line in (directory / "timing.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    require(len(timing) == 103 and len({item["stepId"] for item in timing}) == 103, "TIMING_SAMPLE_COUNT_MISMATCH")
    require({item["stepId"] for item in timing} == {item["stepId"] for item in steps if item["stage"] != "prepare-round"}, "TIMING_STEP_MISMATCH")
    for item in timing:
        require(item["runId"] == run_id and item["status"] == "PASSED" and item["timingStatus"] == "AVAILABLE", "TIMING_CORRELATION_MISMATCH")
        require(math.isfinite(item["handlerProcessingMs"]) and item["handlerProcessingMs"] >= 0, "INVALID_PROCESSING_DURATION")
    require([sum(item["stage"] == stage for item in timing) for stage in ("transform", "load", "query")] == [50, 50, 3], "PROCESSING_SAMPLE_COUNT_MISMATCH")
    for index in range(1, 51):
        pair = [item for item in timing if item.get("batchIndex") == index]
        require([item["stage"] for item in pair] == ["transform", "load"]
                and all(item["batchId"] == f"batch-{index:06d}" for item in pair), "BATCH_TIMING_MISMATCH")
        transform, load = pair
        require(load["transformCompletedEpochMs"] == transform["transformCompletedEpochMs"]
                and load["loadHandlerEntryEpochMs"] == load["handlerEntryEpochMs"]
                and load["handoffLatencyMs"] == load["loadHandlerEntryEpochMs"] - transform["transformCompletedEpochMs"]
                and load["negativeHandoffLatency"] == (load["handoffLatencyMs"] < 0), "HANDOFF_DIFFERENCE_MISMATCH")
    if rds_provenance or "functionProcessingMs" in summary:
        for stage in ("transform", "load", "query"):
            verify_statistics(summary["functionProcessingMs"][stage], [item["handlerProcessingMs"] for item in timing if item["stage"] == stage])
        verify_statistics(summary["handoffLatencyMs"], [item["handoffLatencyMs"] for item in timing if item["stage"] == "load"])
    checks = {}
    for name, dimension in DIMENSIONS.items():
        response = read_json(directory / f"responses/query-{name}.json")
        require(response["runId"] == run_id and response["rulesVersion"] == "teammate-payment-aggregates-v1", "QUERY_CONTRACT_MISMATCH")
        require(groups(response["results"], dimension) == reference[name], "QUERY_GROUP_COUNT_OR_SUM_MISMATCH")
        checks[name] = {"status": "PASSED", "groupsChecked": len(reference[name])}
    return {"rdsProvenance": rds_provenance, "runId": run_id, "queries": checks, "processingSamples": {stage: sum(item["stage"] == stage for item in timing) for stage in ("transform", "load", "query")},
            "handoffSamples": 50, "negativeHandoffSamples": sum(item.get("negativeHandoffLatency", False) for item in timing),
            "summarySha256": digest(directory / "summary.json"), "timingSha256": digest(directory / "timing.jsonl")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--reference-only", action="store_true")
    mode.add_argument("--run-dir", type=Path)
    parser.add_argument("--csv", type=Path, default=ROOT / "test-data/10K_RECORDS.csv")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--require-rds", action="store_true")
    args = parser.parse_args()
    require(not args.report.exists(), "REPORT_EXISTS_DO_NOT_OVERWRITE")
    report = {"status": "FAILED", "scope": "EXACT_10K_CSV_DECIMAL_REFERENCE_NO_AWS_OR_SQL",
              "sourceSha256": CSV_SHA256, "historicalOracleSha256": ORACLE_SHA256}
    try:
        reference = source_reference(args.csv)
        if args.run_dir:
            report.update(verify_run(args.run_dir, reference, args.require_rds))
        report["status"] = "PASSED"
    except Exception as failure:
        report["error"] = str(failure) if type(failure) is ValueError and re.fullmatch(r"[A-Z0-9_]+", str(failure)) else "LOCAL_VERIFICATION_ERROR"
    with args.report.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(f"Verification {report['status']}; report: {args.report}")
    return 0 if report["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
