# Configuration and deployment reproduction

No real database password, access key, session token, credential file, or authentication URL is included. Use existing CLI-managed profile `tcss562-dev` only for separately authorized runs in us-east-2. The source pins the original expected account and user; another deployment requires deliberate guard review.

For Prepare/Load/Query configure `DB_HOST`, `DB_PORT=3306`, `DB_NAME=tcss562_sync_rds_v1`, `DB_TABLE=payments_raw`, `DB_SSL_MODE=VERIFY_IDENTITY`, `DB_SECRET_ARN`, `DB_SECRET_REGION=us-east-2`, `DB_SECRET_CACHE_SECONDS=300`, `TLQ_DB_PROFILE=rds-mysql-v1`, `TLQ_DB_ROLE` (prepare/load/query), and `TLQ_RDS_EXPECTED_HOST`. Use separate role-specific Secrets; configure references only, never secret values in example files. Transform requires no database credentials. Review `RoundTarget.java` for exact guards.

Example environment reference (placeholders are intentionally nonoperational):

```json
{"DB_HOST":"REPLACE_WITH_APPROVED_RDS_HOST","DB_PORT":"3306","DB_NAME":"tcss562_sync_rds_v1","DB_TABLE":"payments_raw","DB_SSL_MODE":"VERIFY_IDENTITY","DB_SECRET_ARN":"REPLACE_WITH_ROLE_SPECIFIC_SECRET_ARN","DB_SECRET_REGION":"us-east-2","DB_SECRET_CACHE_SECONDS":"300","TLQ_DB_PROFILE":"rds-mysql-v1","TLQ_DB_ROLE":"load","TLQ_RDS_EXPECTED_HOST":"REPLACE_WITH_APPROVED_RDS_HOST"}
```

Obtain the public Amazon RDS CA certificate bundle independently from the official RDS trust store. Verify it, import its required CA certificates with JDK keytool into a new PKCS12 certificate-only truststore, and package it at `/var/task/rds-truststore.p12`. Set `JAVA_TOOL_OPTIONS` with `-Djavax.net.ssl.trustStore=/var/task/rds-truststore.p12` and `-Djavax.net.ssl.trustStoreType=PKCS12`; configure any required truststore access locally. Do not reuse or submit private keys or private credential stores. The archived binary truststore and deployment ZIPs were intentionally excluded; rebuilt binaries are not promised byte-identical to archived ZIPs.

The historical target/settings templates include nonsecret original deployment identifiers. They are examples/review artifacts, not current authorization or portable deployment defaults. Populate local copies from approved readbacks and preserve readiness checks. The exact deployed ZIP SHA256 was `9496ba0fea87d8089d16a6edf4f0f344658f7c3162bdcb5eb1833f0fe422456a`; archived JAR SHA256 was `0cf418ac31ebb90b1f4031e5889174499410445cdb8210bf9c93633e061f6bed`.

After reviewing the public certificate-only truststore, create a local ZIP with:

```powershell
.\scripts\package-lambda.ps1 -PublicTruststore C:/local/rds-truststore.p12 -OutputZip C:/local/lambda-new.zip
```

This packaging helper only writes a new local ZIP; it does not deploy.
