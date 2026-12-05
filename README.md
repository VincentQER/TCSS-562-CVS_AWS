# Client-synchronous TLQ source submission

Vince's TCSS 562 contribution, prepared for merging with Joe's team source package. Java 21 Lambda handlers implement Transform, Load, Query, and one preparation step. Bash controls serial HTTP calls, with Python handling IAM signing and evidence. All source, SQL, tests, deployment scripts, and report drafts are included. No AWS command runs during a build.

## Install and build

Install JDK 21, Maven 3.9+, Python 3.10+ and Git Bash. Run commands from this directory. Maven downloads pinned dependencies on the first build; Python uses its standard library. AWS CLI v2 is required only for an explicitly authorized cloud execution. No credentials are supplied in this package.

```bash
mvn clean package
python scripts/test-submission.py
python -m unittest discover -s deployment/aurora -p test_static.py -v
```

The shaded executable is `target/client-sync-tlq.jar`; tests compile to `target/test-classes`. Some historical evidence-verifier tests require excluded private CSVs or archived run artifacts. See `VALIDATION.md` for the actual local checks and limitations. Use `mvn -o package` once dependencies are cached.

## Run conversion and batching locally

Supply your own UTF-8 CSV with the exact 75-column header in `PaymentSchema.java`. Preserve duplicates, strings, empty values, and source order. Do not use the unsupported 176-column dataset.

```bash
java -jar target/client-sync-tlq.jar C:/data/input.csv > converted.json
java -cp target/client-sync-tlq.jar edu.uw.tcss562.tlq.BatchMain C:/data/input.csv test-output/batches-new 200
```

Choose a new output directory and never redirect output over the input. Synthetic loopback tests generate their own data. Real local MySQL setup and hidden password prompts are documented in `deployment/ROUND_PIPELINE.md`. Its preparation replaces the two round tables in the dedicated `tcss562_round_it` database. Review that behavior before manual execution. Do not substitute the older run-isolated schema for the current round schema.

## Current report and configuration

The authoritative latest synchronous report is `evidence/MEMORY_100K_REPORT.md` (2026-11-29). It records 99,998 rows, USD 15,186,617.30, and overall/state/hospital group counts 1/56/136. Input SHA256 is `c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5`. The nominal 100K source is excluded from this package.

Region: us-east-2. Runtime: java21, x86_64, timeout 30 seconds. Memory MB: Prepare 512, Transform 1769, Load 640, Query 1024. Reserved concurrency: Prepare 1, Load 2, Query 2, Transform unreserved. Observed client concurrency is 1. The round prepares once, runs 500 serial Transform/Load pairs (499 x 200 + 198), then three Queries. No automatic Load retry.

Database: RDS MySQL Community 8.4.11, db.m7g.xlarge, Single-AZ, private encrypted 20 GiB gp3, 3000 IOPS, 125 MiB/s; schema `tcss562_sync_rds_v1`. JDBC uses verified TLS, UTF-8, UTC and `STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION`. The query collation is `utf8mb4_0900_ai_ci`. Runtime SQL is `src/main/resources/aurora/payment_aggregates.sql`; its historical directory name does not imply that this report used Aurora. Current round queries scan the prepared table; run_id is tracing, not a row filter. Historical strict run-filtered Query paths remain for prior evidence.

Timing uses custom handler clocks, not SAAF. Handoff includes client/authentication/HTTP/scheduling, and cross-environment clock error is unmeasured. This is one functional/timing observation, not a repeated formal benchmark or proof of warm execution. `report/` contains English paper drafts, tables and limitations; cross-implementation equivalence remains pending.

## Configure and run an authorized cloud round

See `CONFIGURATION.md` and `deployment/SECRETS_CONFIGURATION.md`. Start with the noncredential templates in `deployment/rds-mysql-alignment/rds-target.template.json` and `rds-settings.template.json`, replacing metadata with approved deployment readbacks. Pending templates deliberately fail readiness checks. Do not mark Joe's deployed settings verified based only on the legacy `joeSettingsMatched` flag.

```bash
bash scripts/tlq-round.sh --csv C:/data/100K_RECORDS.csv \
  --prepare-url "$PREPARE_URL" --transform-url "$TRANSFORM_URL" \
  --load-url "$LOAD_URL" --query-url "$QUERY_URL" \
  --auth aws-iam --profile tcss562-dev --region us-east-2 \
  --database-profile rds-mysql-v1 \
  --rds-target-file config/rds-target.local.json \
  --rds-settings-file config/rds-settings.local.json --batch-size 200
```

URLs above are nonsecret endpoint variables, never passwords or credentials. The existing account-specific identity/host/schema guards are intentional and must be reviewed before porting to another account. Readiness verifies the expected nonroot identity; never fall back to default/root. Preparation executes DDL. Load uses one transaction per batch and retains duplicates. Any uncertain request/commit stops the round and retains `.local-round.lock`; reconcile before manual lock removal. Never automatically replay Load.

## Deployment and packaging

Handlers share one Maven artifact: `TransformUrlHandler`, `RoundPrepareUrlHandler`, `LoadUrlHandler`, `QueryUrlHandler`, all under `edu.uw.tcss562.tlq`, with `::handleRequest`. Use AWS_IAM / BUFFERED Function URLs. Build a Lambda ZIP with the shaded JAR at `lib/client-sync-tlq.jar` and a separately generated public RDS CA truststore at ZIP root. Configure JVM truststore settings and verified TLS as described in `CONFIGURATION.md`.

`deployment/aurora/` contains historical infrastructure generators and deployment tooling; `deployment/rds-mysql-alignment/` contains RDS SQL, templates and reviewed configuration. `scripts/execute_*`, recovery and cleanup scripts are historical account-specific orchestration, not a generic installer. They depend on excluded evidence checkpoints and some perform writes. Do not run them as build steps. Review target, identity, permissions, networking, Secrets references and execution-environment refresh after role permission changes before any separately authorized deployment. The temporary RDS admin helper was cleaned up after the historical release.

For the team archive, place this entire directory beside Joe's contribution and zip their common parent. `FILE_MANIFEST.json` inventories submitted files with SHA256. `.git`, credentials, `.env`, raw CSVs, full logs, response payloads, build outputs and caches are excluded. See `AUDIT.md`, `VALIDATION.md` and `evidence/GITHUB_DIFFERENCES.txt` for exact scope and remaining reproduction requirements.
