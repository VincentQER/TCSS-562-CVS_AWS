# Local MySQL Load Integration Tests

Target: user-installed Oracle MySQL 8.4.9, 127.0.0.1:3306. The user manually created schema/tables/account/password/grants and confirmed login.
Keep initialization SQL for review, not automatic reexecution. The real JDBC runner passed; report review did not execute database writes for the user.
JDBC doubles are not real database validation; local 8.4.9 never replaces selected-Aurora validation.

## Isolation/scope

- Dedicated tlq_load_it database and 'tlq_load_it'@'127.0.0.1' user, local TCP/TLS only.
- payments_raw and payments_rollback, InnoDB.
- INSERT/SELECT only on those tables; no DELETE/UPDATE/CREATE/ALTER/DROP/GRANT OPTION/global rights.
- Table names stay in the test database; only read-only system metadata for identity/version/existence. No unrelated business data.
- Stop on any same-name schema/user, never overwrite/delete/reuse automatically.
- SQL contains no passwords/random password generation/IF NOT EXISTS/global-setting changes.
- DDL/account operations are not one rollbackable transaction. Stop on any failed step, retaining created objects for review.

## Fixture schema, not final business schema

payments_raw has 77 columns: generated test_row_id, run_id, and all 75 JSON-named business columns.
test_row_id is a local surrogate only; no uniqueness on Record_ID/content/run_id.
run_id is provisional VARCHAR(128) with ordinary index; business columns LONGTEXT NOT NULL.
utf8mb4/utf8mb4_0900_bin, length 128, and primary key are local choices, not a final shared contract.
Preserve empty strings; HTTP accepts only the 75 business fields, no client test_row_id.
payments_rollback copies the schema and adds CHECK rejecting changeType='__TLQ_IT_FORCE_FAIL__'. This is SQL failure injection only: second-row rejection must undo the first, not a business/date/amount validation rule.

## Historical manual setup order (Git Bash)

User-executed commands, not performed automatically here. Run from repository root. Check the specified mysqladmin.exe exists first; otherwise stop, never install/substitute tools.
Every -p has no adjacent password; enter at hidden prompts only. No set -x, tee, or terminal recording.

1. Read-only existence check with hidden root password:

```bash
"C:/Program Files/MySQL/MySQL Server 8.4/bin/mysql.exe" --no-defaults --no-login-paths --protocol=TCP --host=127.0.0.1 --port=3306 --ssl-mode=REQUIRED --user=root -p < deployment/mysql-local/00-preflight.sql
```

Require actual Oracle MySQL 8.4.9 and empty target-schema/user queries; stop on errors/existing objects.

2. Create dedicated schema/tables and a local account without data privileges, one root prompt per command:

```bash
"C:/Program Files/MySQL/MySQL Server 8.4/bin/mysql.exe" --no-defaults --no-login-paths --protocol=TCP --host=127.0.0.1 --port=3306 --ssl-mode=REQUIRED --user=root -p < deployment/mysql-local/01-schema.sql
"C:/Program Files/MySQL/MySQL Server 8.4/bin/mysql.exe" --no-defaults --no-login-paths --protocol=TCP --host=127.0.0.1 --port=3306 --ssl-mode=REQUIRED --user=root -p < deployment/mysql-local/02-bootstrap-user.sql
```

Confirm each succeeds before the next; no --force. DDL/accounts cannot be undone by a blanket ROLLBACK.
The new account temporarily has no password or data privileges; immediately complete password setup, not an extended usable state.
If server policy rejects this method, stop/report without weakening global password policy or using plaintext arguments.

3. Set the new password interactively; password must be the final argument, with no value afterward:

```bash
"C:/Program Files/MySQL/MySQL Server 8.4/bin/mysqladmin.exe" --no-defaults --no-login-paths --protocol=TCP --host=127.0.0.1 --port=3306 --ssl-mode=REQUIRED --user=tlq_load_it --skip-password password
```

--skip-password is only for the just-created passwordless account, avoiding an old-password prompt. The tool then asks/confirm the new password invisibly.
Never add passwords to commands/SQL/chat or generate them automatically for this local procedure.
mysqladmin sends password-management SQL. Standard MySQL password logging redacts it, but raw logging, third-party audit, or external recording may bypass redaction. If configured, stop and review logging first without changing global settings.

4. Only after successful password setup, apply minimal grants:

```bash
"C:/Program Files/MySQL/MySQL Server 8.4/bin/mysql.exe" --no-defaults --no-login-paths --protocol=TCP --host=127.0.0.1 --port=3306 --ssl-mode=REQUIRED --user=root -p < deployment/mysql-local/03-grants.sql
```

5. Verify using the project user with hidden input:

```bash
"C:/Program Files/MySQL/MySQL Server 8.4/bin/mysql.exe" --no-defaults --no-login-paths --protocol=TCP --host=127.0.0.1 --port=3306 --ssl-mode=REQUIRED --user=tlq_load_it -p --database=tlq_load_it
```

At the mysql prompt, execute read-only:

```sql
SELECT VERSION(), CURRENT_USER(), DATABASE();
SHOW GRANTS;
SHOW CREATE TABLE tlq_load_it.payments_raw;
SHOW CREATE TABLE tlq_load_it.payments_rollback;
SELECT COUNT(*) FROM tlq_load_it.payments_raw;
SELECT COUNT(*) FROM tlq_load_it.payments_rollback;
```

Expect CURRENT_USER()=tlq_load_it@127.0.0.1 and initially zero rows in both tables. SHOW GRANTS may also show USAGE/REQUIRE SSL, but no extra data privileges.
No FLUSH PRIVILEGES or changes to old accounts. Stop on another Host/account/object or incorrect privileges; never widen Host/grants automatically.

## Real JDBC test entry point

`src/test/java/edu/uw/tcss562/tlq/MysqlIntegrationMain.java` is test-only; Maven does not automatically run it against a database.
From repository root Git Bash, build classes/JAR then run:

```bash
mvn clean package
winpty java -cp 'target/test-classes;target/client-sync-tlq.jar' edu.uw.tcss562.tlq.MysqlIntegrationMain
```

winpty supplies the interactive console, not a password pipe. If Java is not on PATH, use `"C:/Program Files/Eclipse Adoptium/jdk-21.0.13.9-hotspot/bin/java.exe"`.
Without winpty, run the same Java command without winpty in Windows Terminal PowerShell. Java still uses hidden input.
On No secure console, stop; no plaintext/environment/file/argument fallback.

CSV-only preflight without a database connection:

```bash
java -cp 'target/test-classes;target/client-sync-tlq.jar' edu.uw.tcss562.tlq.MysqlIntegrationMain --check-inputs
```

Read test-data/1K_RECORDS.csv and 10K_RECORDS.csv, falling back to repository-root filenames; require 998/9998 records first.
Fresh random run IDs, at most 200 records per batch. Compare all records/fields for 200 real rows, duplicate pair, two isolated runs, CHECK rollback, full 1K/10K.
Full loads use 5/50 batches; retain old data and never automatically retry.
Before writes, save run IDs to ignored `test-output/mysql-integration-it-<UUID>.json`, then update case states.
Reports include status/run/count/version/TLS metadata, not passwords or full JDBC errors.
User output ALL REAL MYSQL TESTS PASSED, session it-159a3602-19b7-48b9-9c54-6c0f45d67514; see [progress](../PROGRESS.md).
Stop on failure/uncertainty and preserve data/reports, never auto-rerun. Missing PASSED/partial report counts do not prove rollback.

The actual manual runner implements the five user-requested case categories. Historical empty-batch/manual replay/HTTP→real-JDBC scenarios below were not added to that runner.
Use System.console().readPassword() or equivalent hidden input, current-process JDBC memory only. Without it, stop; no Maven -D, logs/files/arguments/environment passwords, or secret-file reading.
The production factory accepts configuration; this test builds an in-memory map from interactive input and injects JdbcLoadService.ConnectionFactory with the same properties/metadata checks, without reading actual DB_PASSWORD or changing handlers.
Fixed target 127.0.0.1:3306/tlq_load_it, project user/table privileges only; no root tests or automatic schema/cleanup.
Every SELECT binds the fresh run_id. Use actual Connector/J/JdbcLoadService, no mock and no outer transaction masking Load's own commit boundary.
An independent observer confirms commits/rollbacks. Record VERSION, driver, engine, SQL mode, charset/collation, not credentials.
Local TLS REQUIRED is not Aurora VERIFY_IDENTITY validation.

| Case | Action | Independent observation |
| --- | --- | --- |
| Real batch INSERT | First 200 real rows, run A | committedRecords=200, exactly 200 matching 75-field rows |
| Duplicates | Two identical objects in fresh run B | Return 2, retain both, identical Record_ID allowed |
| Isolation | Same data in fresh C/D | Independent counts; no other run returned |
| No idempotency (historical plan) | Manually invoke identical Load twice in dedicated E | N each, 2N total; controlled experiment, not automatic retry |
| Full rollback | payments_rollback, valid first row and forced-marker second row | Failure/no success count, zero rows in that run; earlier runs unaffected |
| Empty batch (historical plan) | Empty array | Return 0, no new data |
| HTTP→JDBC (historical plan) | Actual LoadUrlHandler with interactive configuration, plain/Base64 event | HTTP 200/committed count, visible real rows |

Rollback must use structurally valid 75-field JSON and fail inside database execution, not a missing-field substitute.
No service shutdown/KILL-other-session fault injection. Network COMMIT uncertainty remains unit-covered, not claimed real-tested.
Never automatically retry, clean, or resend uncertain commits. Cleanup requires separately reviewed test-database-only SQL.
COUNT preserves duplicates. Amount SUM/AVG is outside this Load milestone; precision/null/conversion rules require agreement.

## References

- https://dev.mysql.com/doc/refman/8.4/en/mysqladmin.html
- https://dev.mysql.com/doc/refman/8.4/en/password-logging.html
- https://dev.mysql.com/doc/refman/8.4/en/create-table-check-constraints.html
