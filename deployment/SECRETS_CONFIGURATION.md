# Load/Query Database Credential Configuration

Status: local implementation and test doubles completed. No real Secrets Manager calls or secret creation; Aurora, cloud permissions, and networking remain unverified.

## Two mutually exclusive modes

Connection settings remain DB_HOST, DB_NAME, DB_TABLE, optional DB_PORT=3306 and DB_SSL_MODE=VERIFY_IDENTITY. Secret host/port/dbname fields never override these settings.

| Mode | Configuration |
| --- | --- |
| Local | DB_USER/DB_PASSWORD, supplied in memory by existing console.readPassword entry points; never via command arguments or password files |
| Secrets Manager | DB_SECRET_ARN required; do not set DB_USER or DB_PASSWORD, even to empty strings |

SecretString must be a JSON object containing nonempty string username/password fields. Other fields in RDS-managed secrets are accepted but ignored. SecretBinary is unsupported. Reject duplicate keys, trailing content, missing/null/non-string/empty credentials. Do not trim or print credentials.

- DB_SECRET_REGION defaults to the full ARN's region; an explicit region must match. Do not infer it from the CLI login region.
- DB_SECRET_CACHE_SECONDS defaults to 300, accepts integers 0–3600; 0 fetches for every new connection.
- AWS SDK for Java 2.x uses its default credential chain, without hardcoded keys or a pinned profile. Lambda uses its execution role. Local AWS integration was not exercised.
- Read AWSCURRENT with a 5-second API timeout, 4-second attempt timeout, maxAttempts=1; no automatic Secret request retry.
- No project setting for arbitrary endpoint overrides. Tests inject Reader/JDBC doubles rather than real clients.

## Cache and failure semantics

Each Load/Query handler lazily reuses one factory. Each factory synchronizes an in-process cache using a monotonic TTL clock. Invalid configuration is not cached and can be checked on a later invocation. No cross-environment or disk cache; fetch only when preparing a new JDBC connection.
Rotation may remain invisible until TTL expires. Do not change credentials on existing connections. Each invocation opens its own connection; no pool is introduced.
Discard an expired entry before refreshing; do not use it after refresh failure or fall back to a local password. Connection-establishment/schema-check failures also invalidate the cache and terminate this call. Only a later independent call fetches again; no immediate reconnect.
Failures after connecting retain existing INSERT/COMMIT/Query handling. Do not refresh, reconnect, or replay an INSERT because a database operation failed. Uncertain commits still stop the experiment without automatic retry.

Replace SDK/parser/connection errors with fixed safe errors, discarding original causes, suppressed exceptions, and chains. Connection errors retain only a well-formed SQLState and numeric error code. Handlers keep generic responses, never secret contents.
Do not enable SDK/HTTP wire logs, environment dumps, or credential-bearing heap dumps. Credentials remain Java strings in memory; invalidation releases cache references, not a guarantee of string erasure. DatabaseCredentials.toString is always redacted.

## Validation and deployment boundaries

Synthetic Reader/Connector tests cover validation, duplicate keys, exception redaction, cache hits/expiry/disable/invalidation, failed-refresh recovery, conflicting modes, successful connection reuse, and no reconnect after failure. No real secrets/credential files/database were accessed.
Existing local hidden-input entry points are unchanged; real MySQL integration was not rerun for this change.
Deployment still requires review of exact-secret GetSecretValue, customer-managed KMS permissions if used, private endpoint/network, RDS CA trust, and account initialization. See the [SDK default chain](https://docs.aws.amazon.com/sdk-for-java/latest/developer-guide/credentials-chain.html).

Historical result: Maven succeeded; 58 Java tests (8 new credential tests) and 8 Python/local HTTP tests passed. No synthetic sensitive marker appeared in reports. These are not real Secrets Manager/MySQL/Aurora integration results.
