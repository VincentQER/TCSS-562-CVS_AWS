# Real Prepare handler: two local MySQL rounds

Status: real execution completed and reviewed on 2026-11-13. `test-output/local-prepare-real-8b65797a-15a3-4a1d-aa9b-75ab85408d04/verification.json` is PASSED / COMPLETE for both complete rounds and the expected failure case. This is local functional validation only, not a benchmark or cloud validation. The report archive is under `test-output/archives/local-prepare-real-20261113-8b65797a-15a3-4a1d-aa9b-75ab85408d04`. The instructions below remain reproduction reference; no rerun is needed for this completed milestone.

## Exact target and account

Only `127.0.0.1:3306/tcss562_round_it` is used. The only objects that can be dropped/recreated are:

- `tcss562_round_it.payments_raw`
- `tcss562_round_it.loaded_destination_objects`

The account is the existing `tlq_load_it@127.0.0.1`, using the same local TLS connection and table permissions that passed the previous real validation: CREATE/DROP/SELECT/INSERT on payments_raw, and CREATE/DROP/SELECT on loaded_destination_objects. No new account or grant is expected. No database creation/deletion, old database connection, IAM/Secrets Manager access, or AWS operation is performed. This run replaces only prior data in the isolated test database; earlier reports are preserved.

## One manual operation

Use an interactive PowerShell terminal, with no other client using this test database. The updated JAR/test classes have already been built locally; no old test suite needs rerunning. Run:

```powershell
Set-Location 'C:\Users\Vince\projects\TCSS-562-CVS_AWS'
java -cp "target/test-classes;target/client-sync-tlq.jar" edu.uw.tcss562.tlq.LocalPrepareValidationMain
```

Enter the existing local password once at the hidden Java console prompt. Do not paste it into chat, command arguments, files, logs, or environment variables. No second adapter terminal, separate verifier command, or administrator password is needed. The runner holds credentials only in its process and starts/stops its own loopback HTTP adapter.

The old `validate-round-local.ps1` path runs the local preparation CLI, so it is not the entry for this specific test. This runner still invokes the existing Bash synchronous pipeline; it is a test harness, not a deployment framework.

## What the command verifies

1. Preflight checks both complete CSV inputs, the secure console, selected local database, and exact authenticated account before any DROP.
2. The first round uses the actual `RoundPrepareUrlHandler` over loopback HTTP, real local JDBC preparation, and the current Transform/Load/Query handlers. It loads full 1K (998 rows/5 batches). Handler observations must show exactly one Prepare, then all Transform/Load pairs, then three Query calls.
3. A fresh raw-row observer checks all 75 fields and run/source provenance against the original CSV. A separate CSV/BigDecimal oracle computes overall, state, and hospital COUNT/SUM without using any SQL aggregate as its reference. Every label/count/sum must match the HTTP result. Result order is not used as an arithmetic reference.
4. The second round uses full 10K (9,998 rows/50 batches). Before preparation, the first round must still have 998 rows; after preparation, both tables must be empty. After loading, the total must be exactly 9,998, the previous run ID must have zero rows, all 75 fields must match only the second CSV, and every group must match the independent CSV reference. Accumulating 10,996 rows fails.
5. A third, deliberately failing preparation attempt uses an actual closed local JDBC connection, causing the real Prepare handler to return HTTP 500 before DDL. No privilege is revoked and no fabricated HTTP failure response is substituted. The Bash client must issue no Transform, Load, or Query request. The complete second-round stored data must remain unchanged.
6. The failure lock must be retained by Bash. Only after the controlled failure is fully reconciled by observing no downstream calls and unchanged rows does the harness remove its own known empty lock directory. Unexpected failure leaves the lock for manual reconciliation and stops without retry.

The production handler constructor remains fixed to cloud v2 and the dedicated preparation secret. A package-private test adapter injects only localhost JDBC and changes the acknowledgement's database to the fixed isolated local name; it does not add an arbitrary request-selected database or weaken cloud configuration guards. This run validates the real handler protocol, preparation SQL, current application handlers, and Bash ordering; it cannot validate AWS IAM, Secrets Manager, VPC networking or Aurora behavior.

The CSV oracle treats input labels exactly rather than guessing Unicode database-collation equivalence. These two inspected inputs have raw label counts 36/1 and 51/5 for state/hospital, matching the prior observed groups. Any unexpected label merging or mismatch fails validation. Amount arithmetic independently follows the supplied numeric grammar and two-place half-up decimal conversion for these inputs; overflow is rejected by the oracle instead of guessing server clipping behavior. Production SQL is unchanged.

## Evidence and success criterion

Artifacts use a fresh `test-output/local-prepare-real-<unique-id>` directory. It contains a top-level `verification.json`, separate per-round client artifacts, `prepare-handler-verification.json` files with every CSV reference group, and expected-failure artifacts. Input and JAR hashes are recorded. No earlier report is overwritten.

Accept the run only if the top-level report is `status=PASSED`, `stage=COMPLETE`, both rounds report exactly one prepare request, round two reports `priorRunRows=0`, and the failure case reports one failed Prepare with zero Transform/Load/Query requests. The final console line says `ALL LOCAL PREPARE VALIDATION CHECKS PASSED`.

This is local functional correctness validation, not a formal benchmark. The completed operation and report have now been reviewed. Its failure lock was already reconciled by the harness, and the subsequent socket/lock check found no test-port listener/connection or remaining lock; the review deleted nothing.
