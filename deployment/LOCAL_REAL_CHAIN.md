# Real Local TLQ End-to-End Validation Entry Point

Target: Bash → loopback HTTP → actual Transform/Load/Query handlers → real MySQL.
At entry-point preparation, 50 Java unit/loopback HTTP tests passed, but no password was obtained or database automatically contacted. That preparation alone was not a passed real chain test. Later report evidence is in PROGRESS.md.
Keep previous HTTP-double and separate Load/Query reports distinct from this real full-chain result.

## Manual execution (repository root, Git Bash)

The preparation build used mvn clean package. Ensure Python is available to Git Bash; select installed executables if necessary:

```bash
cd 'C:/Users/Vince/projects/TCSS-562-CVS_AWS'
export TLQ_PYTHON='C:/Python314/python.exe'
winpty 'C:/Program Files/Eclipse Adoptium/jdk-21.0.13.9-hotspot/bin/java.exe' \
  --add-modules jdk.httpserver \
  -cp 'target/test-classes;target/client-sync-tlq.jar' \
  edu.uw.tcss562.tlq.LocalRealTlqMain
```

Enter only the tlq_load_it database password at Java's hidden console prompt, never the root password.
Fail immediately without a secure console or on wrong identity/version. Do not accept passwords through arguments, environment variables, files, or pipes.
Keep the password only in the parent Java process's in-memory JDBC settings, never Bash/Python children or HTTP clients.
TLQ_BASH can select Git Bash; the Windows default is C:/Program Files/Git/usr/bin/bash.exe.

## Actual workflow

1. Read complete 1K_RECORDS.csv from test-data/ or the repository root; require 998 records and independently compute reference aggregates.
2. Verify the project user, MySQL 8.4.9, 127.0.0.1:3306/tlq_load_it, and existing payments_raw text InnoDB table.
3. Start a temporary Java HTTP server bound only to 127.0.0.1, without installing a service or simulating database operations.
4. /transform calls TransformUrlHandler; /load calls LoadUrlHandler/JdbcLoadService; /query calls QueryUrlHandler/JdbcQueryService. Reuse real conversion, validation, transactions, and SQL aggregation.
5. Invoke scripts/tlq-sync.sh --auth none with 200-record batches: 200/200/200/200/198.
6. Bash creates a fresh run_id. On the first request, the service checks that it has no existing rows and admits only that run, protecting previous experiments.
7. Execute real HTTP Transform→Load for each batch, checking exact JSON forwarding and committed counts; query unfiltered COUNT/SUM/AVG only after five successes.
8. Check the Bash summary: 998 committed, 5 batches, 11 HTTP calls in order; compare count/amountCount/sum/avg with source references.
9. Open an independent JDBC observer, WHERE run_id=? ordered by test_row_id, and compare all 75 fields of all 998 records with no missing/extra/changed rows.
10. Stop the temporary server after Bash exits. Retain new records and reports; never delete/overwrite older experiments.

Stop on failure without Load retry or deleting partial commits. Preserve available run_id, Bash summary, and adapter state.
Do not create/modify schemas, tables, users, permissions, or AWS resources. The only database writes are ordinary Load INSERTs for the fresh run_id.

## Reports and timing

Ignored directory: test-output/local-real-tlq-<UUID>/.

- verification.json: PASSED/FAILED, failure stage/redacted diagnostics, expected/actual aggregates, independent 75-field comparison.
- runs/<run_id>/summary.json and metrics.jsonl: HTTP status, counts, step and total elapsed times.
- runs/<run_id>/responses/: actual handler responses.
- adapterSteps: server handlerElapsedMs and adapterElapsedMs.
- clientTotalElapsedMs: Bash run time; bashProcessElapsedMs additionally includes parent launch and Bash startup/exit overhead.

handlerElapsedMs includes JDBC connect/schema checks, INSERT/transaction, or SQL aggregation; it is not pure SQL execution time.
All observations are local functional measurements including process startup, cold JVM/JIT, client validation, and contention, not cloud Lambda/Aurora performance/cost.
Report scope: LOCAL_FUNCTIONAL_VALIDATION_ONLY_NOT_CLOUD_PERFORMANCE.
Never write passwords, authorization headers, or raw JDBC errors. Aggregates are test results, not credentials.

Mark the chain passed only when this message is printed and verification.json is PASSED / COMPLETED:

```text
ALL LOCAL REAL TLQ CHAIN TESTS PASSED; LOCAL FUNCTIONAL DATA, NOT CLOUD PERFORMANCE
```

Supply the final verification.json for review; do not invent timings before reading the actual report.
Real Aurora, deployed Load/Query, complete AWS_IAM three-endpoint flow, and formal performance comparison remain unverified.
