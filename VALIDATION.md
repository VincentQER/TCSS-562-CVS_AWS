# Local validation

Performed from the independent submission directory on 2026-12-04 (America/Los_Angeles). No AWS calls, real database connection, commit, push or upload occurred.

- `mvn -o package`: PASSED; 145 tests, zero failures/errors/skips. The sandbox initially could not access the local Maven cache; the approved offline run completed using installed dependencies. Maven Shade emitted duplicate license/manifest resource warnings.
- `python -m unittest discover -s deployment/aurora -p test_static.py -v`: PASSED; 25 tests, with AWS/subprocess calls intercepted.
- Full Python discovery: 47 tests ran, with six errors: three tests need omitted historical snapshots/packages and three class setups need the excluded 1K/10K/100K source CSVs. These are missing reproduction inputs, not claimed passes. Existing test logic was preserved.
- `python scripts/test-submission.py`: the portable subset excludes exactly those three historical test methods and the three CSV-dependent modules. It runs the unchanged synthetic loopback/client/signing/round/readiness/receipt tests. Final counts are recorded below.

To reproduce portable checks, install dependencies, run `mvn package`, then `python scripts/test-submission.py` and the deployment static command above. Full discovery additionally requires original files at the paths shown in the historical tests. Do not fabricate replacements for hash-pinned payment data. The test runner prints every exclusion explicitly.

Source fingerprint comparison and archived artifact hashes are documented in AUDIT.md and evidence/SOURCE_VERSION_CHECK.json. All packaged Java/SQL/client behavior remains byte-identical to the selected local source. Build outputs, temporary test evidence and bytecode are removed before archiving. The only new scripts are portable test selection and local Lambda ZIP packaging; neither invokes AWS.

Portable result: PASSED, 44 tests in 36.244 seconds, no failures/errors. Syntax validation: 68 Python ASTs, 79 JSON documents and 3 Bash scripts passed before adding the two small submission helpers. The final portable test helper also parsed successfully.
