package edu.uw.tcss562.tlq;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.sql.Connection;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import software.amazon.awssdk.core.client.config.ClientOverrideConfiguration;
import software.amazon.awssdk.http.urlconnection.UrlConnectionHttpClient;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.retries.StandardRetryStrategy;
import software.amazon.awssdk.services.secretsmanager.SecretsManagerClient;
import software.amazon.awssdk.services.secretsmanager.model.ResourceNotFoundException;
import software.amazon.awssdk.services.secretsmanager.model.Tag;
import software.amazon.awssdk.services.secretsmanager.model.SecretsManagerException;

/** Temporary, exact-target administrator tool. No retries, cleanup, or arbitrary SQL. */
public final class RdsAdminOnceHandler implements RequestHandler<Map<String, Object>, Map<String, Object>> {
    static final String FUNCTION = "tcss562-sync-rds-admin-once";
    static final String HOST = "tcss562-sync-rds-mysql.cj6ke4cew4eg.us-east-2.rds.amazonaws.com";
    static final String DATABASE = "tcss562_sync_rds_v1";
    static final String PREFIX = "arn:aws:secretsmanager:us-east-2:803964124311:secret:";
    static final String MASTER = PREFIX + "rds!db-ada3daf6-328b-43e2-a2d2-57554f59cec8-iqHI2M";
    static final List<String> ROLES = List.of("prepare", "load", "query");
    static final String LOCK = "tcss562_sync_rds_v1_admin_initialization";
    static final ObjectMapper JSON = new ObjectMapper();
    static final String RECOVERY_ID = "0491946a-c634-4582-beea-20abdbbe6299";
    static final String PREPARE_ARN = PREFIX + "tcss562-sync/rds-v1/prepare-MiGVgc";
    static final String PREPARE_VERSION = "ef9ad278-9898-36bb-8b7c-6bf91bf45470";
    static final String LOAD_ARN = PREFIX + "tcss562-sync/rds-v1/load-eGrJXH";
    static final String LOAD_VERSION = "c7aa777b-d040-38f1-a776-1badf7a5b2c6";
    record CreatedSecret(String arn, String versionId) { }
    static final class SafeSecretFailure extends RuntimeException {
        final String code, requestId;
        SafeSecretFailure(SecretsManagerException failure) {
            super("Secret request failed", null, false, false);
            String candidate = failure.awsErrorDetails() == null ? "" : failure.awsErrorDetails().errorCode();
            code = candidate != null && candidate.matches("[A-Za-z][A-Za-z0-9]{0,79}") ? candidate : "UNCLASSIFIED";
            String request = failure.requestId();
            requestId = request != null && request.matches("[A-Za-z0-9-]{1,128}") ? request : "UNAVAILABLE";
        }
    }
    record Metadata(String arn, String initializationId, String project, Map<String, List<String>> versions,
                    boolean rotating) {
        Metadata(String arn, String initializationId) { this(arn, initializationId, "", Map.of(), false); }
    }
    interface Store {
        Metadata describe(String name);
        DatabaseCredentials read(String arn);
        default DatabaseCredentials readPinned(String arn, String version) { throw new IllegalStateException("Pinned read unavailable"); }
        default CreatedSecret createRecorded(String role, DatabaseCredentials credential, String id) {
            throw new IllegalStateException("Acknowledged creation metadata unavailable");
        }
        String create(String role, DatabaseCredentials credential, String initializationId);
    }
    private final Map<String, String> environment;
    private final Store store;
    private final MysqlConnectionFactory.Connector connector;
    private final java.util.function.Supplier<String> passwords;

    public RdsAdminOnceHandler() {
        this(System.getenv(), new AwsStore(), java.sql.DriverManager::getConnection, RdsAdminOnceHandler::password);
    }
    RdsAdminOnceHandler(Map<String, String> environment, Store store,
            MysqlConnectionFactory.Connector connector, java.util.function.Supplier<String> passwords) {
        this.environment = Map.copyOf(environment); this.store = store; this.connector = connector; this.passwords = passwords;
    }
    static String name(String role) { require(ROLES.contains(role)); return "tcss562-sync/rds-v1/" + role; }
    static String user(String role) { require(ROLES.contains(role)); return "tlq_" + role + "_rds"; }
    static String password() {
        byte[] bytes = new byte[36]; new SecureRandom().nextBytes(bytes);
        // Fixed ASCII alphabet avoids SQL-mode-dependent password escaping and meets complexity rules.
        return "Aa7!" + HexFormat.of().formatHex(bytes);
    }
    static final class State {
        String stage = "VALIDATE_REQUEST";
        boolean writes, ddl;
        final Map<String, String> secretArns = new LinkedHashMap<>();
        final List<String> attempted = new ArrayList<>();
        final List<String> completed = new ArrayList<>();
        final Map<String, Object> evidence = new LinkedHashMap<>();
    }
    @Override public Map<String, Object> handleRequest(Map<String, Object> event, Context context) {
        var state = new State();
        try {
            require(event != null && event.get("operation") instanceof String);
            String op = (String) event.get("operation");
            if (Set.of("stageQuerySecret", "inspectExactRecovery", "resumeExactRecovery").contains(op)) {
                state.stage = "VALIDATE_CONFIGURATION"; validateConfiguration();
                return exactRecovery(event, state, op);
            }
            if (Set.of("recoveryInspect", "recover").contains(op)) {
                state.stage = "VALIDATE_CONFIGURATION";
                validateConfiguration();
                return recover(event, state, "recover".equals(op));
            }
            boolean initialize = "initialize".equals(op);
            require(Set.of("inspect", "initialize", "verify").contains(op));
            require(initialize ? event.keySet().equals(Set.of("operation", "inspectionSha256", "approvedCharset",
                    "approvedCollation", "acknowledgeDdlAutoCommit", "acknowledgeNoAutomaticRetry"))
                : event.keySet().equals(Set.of("operation")));
            state.stage = "VALIDATE_CONFIGURATION";
            validateConfiguration();
            if (initialize) {
                require(Boolean.TRUE.equals(event.get("acknowledgeDdlAutoCommit"))
                    && Boolean.TRUE.equals(event.get("acknowledgeNoAutomaticRetry"))
                    && "utf8mb4".equals(event.get("approvedCharset"))
                    && "utf8mb4_0900_ai_ci".equals(event.get("approvedCollation"))
                    && event.get("inspectionSha256") instanceof String hash && hash.matches("[a-f0-9]{64}"));
            }
            if ("verify".equals(op)) {
                verifyApplications(state); return result("VERIFIED", state);
            }
            state.stage = "READ_MASTER";
            var master = store.read(MASTER); require("admin".equals(master.username));
            state.stage = "CONNECT_ADMIN_TLS";
            try (var connection = connect(master, false)) {
                state.stage = "INSPECT_READ_ONLY";
                var snapshot = inspect(connection);
                state.evidence.put("inspection", snapshot);
                String hash = digest(snapshot);
                state.evidence.put("inspectionSha256", hash);
                if (!initialize) return result("INSPECTED", state);
                state.stage = "CHECK_INSPECTION_APPROVAL";
                require(hash.equals(event.get("inspectionSha256")));
                require("1".equals(snapshot.get("tlqExists")) && "0".equals(snapshot.get("targetExists"))
                    && "0".equals(snapshot.get("targetAccounts")));
                for (String role : ROLES) require("ABSENT".equals(snapshot.get(role + "Secret")));
                state.stage = "ACQUIRE_INITIALIZATION_LOCK";
                require("1".equals(scalar(connection, "SELECT GET_LOCK('" + LOCK + "', 0)")));
                try {
                    // The lock is connection-scoped, never taken by inspect. Recheck all guards after acquiring it.
                    require(hash.equals(digest(inspect(connection))));
                    initialize(connection, state);
                } finally {
                    // Closing the connection releases GET_LOCK even on uncertain failure; no mutation retry or rollback.
                }
            }
            verifyApplications(state);
            return result("INITIALIZED", state);
        } catch (Exception failure) {
            // Do not log/return exception text, cause, stack trace, credentials, SQL or SDK payloads.
            if (failure instanceof SQLException sql) {
                String code = sql.getSQLState();
                if (code != null && code.matches("[A-Z0-9]{5}")) state.evidence.put("sqlState", code);
                state.evidence.put("sqlErrorCode", sql.getErrorCode());
            }
            if (failure instanceof SafeSecretFailure safe) {
                state.evidence.put("secretServiceErrorCode", safe.code);
                state.evidence.put("secretServiceRequestId", safe.requestId);
            }
            return result("STOPPED", state);
        }
    }
    private void validateConfiguration() {
        require("us-east-2".equals(environment.get("AWS_REGION")) && FUNCTION.equals(environment.get("AWS_LAMBDA_FUNCTION_NAME"))
            && HOST.equals(environment.get("DB_HOST")) && DATABASE.equals(environment.get("DB_NAME"))
            && MASTER.equals(environment.get("MASTER_SECRET_ARN")) && "VERIFY_IDENTITY".equals(environment.get("DB_SSL_MODE")));
        require(!environment.containsKey("DB_PASSWORD") && !environment.containsKey("DB_USER")
            && !environment.containsKey("DB_SECRET_ARN"));
        String id = environment.get("INITIALIZATION_ID");
        require(id != null && UUID.fromString(id).toString().equals(id));
    }
    private Connection connect(DatabaseCredentials credential, boolean selectDatabase) throws SQLException {
        Properties props = new Properties();
        props.setProperty("user", credential.username); props.setProperty("password", credential.password);
        props.setProperty("sslMode", "VERIFY_IDENTITY"); props.setProperty("fallbackToSystemTrustStore", "false");
        props.setProperty("trustCertificateKeyStoreUrl", "file:/var/task/rds-truststore.p12");
        props.setProperty("trustCertificateKeyStoreType", "PKCS12");
        props.setProperty("trustCertificateKeyStorePassword", "changeit"); // Public CA-only store, not a database credential.
        props.setProperty("connectTimeout", "5000"); props.setProperty("socketTimeout", "20000");
        props.setProperty("autoReconnect", "false"); props.setProperty("autoReconnectForPools", "false");
        props.setProperty("characterEncoding", "UTF-8"); props.setProperty("jdbcCompliantTruncation", "true");
        props.setProperty("continueBatchOnError", "false"); props.setProperty("rewriteBatchedStatements", "false");
        // Client-side binding for account-management DDL; never interpolate a password into source/output.
        props.setProperty("useServerPrepStmts", selectDatabase ? "true" : "false");
        try { return connector.connect("jdbc:mysql://" + HOST + ":3306/" + (selectDatabase ? DATABASE : ""), props); }
        finally { props.clear(); }
    }
    private Map<String, Object> inspect(Connection connection) throws Exception {
        Map<String, Object> snapshot = new TreeMap<>();
        String[] expressions = {"VERSION()", "@@GLOBAL.character_set_server", "@@GLOBAL.collation_server", "@@GLOBAL.sql_mode",
            "@@GLOBAL.time_zone", "@@system_time_zone", "@@lower_case_table_names", "@@default_storage_engine",
            "@@SESSION.character_set_client", "@@SESSION.character_set_connection", "@@SESSION.character_set_results",
            "@@SESSION.collation_connection", "@@SESSION.sql_mode", "@@SESSION.time_zone"};
        String[] names = {"engineVersion", "character_set_server", "collation_server", "global_sql_mode", "global_time_zone",
            "system_time_zone", "lower_case_table_names", "default_storage_engine", "character_set_client", "character_set_connection",
            "character_set_results", "collation_connection", "session_sql_mode", "session_time_zone"};
        for (int i = 0; i < expressions.length; i++) snapshot.put(names[i],
            names[i].equals("character_set_results") ? nullableScalar(connection, "SELECT " + expressions[i])
                : scalar(connection, "SELECT " + expressions[i]));
        require(String.valueOf(snapshot.get("engineVersion")).matches("8\\.4\\.11(?:-[A-Za-z0-9._-]+)?"));
        require("InnoDB".equalsIgnoreCase(String.valueOf(snapshot.get("default_storage_engine"))));
        require(scalar(connection, "SELECT CURRENT_USER()").startsWith("admin@"));
        // Inspect reports an incompatible SQL mode rather than mutating it; initialize refuses it later.
        snapshot.put("canonicalSqlModeCompatible", compatible(String.valueOf(snapshot.get("session_sql_mode")))
            && compatible(String.valueOf(snapshot.get("global_sql_mode"))));
        snapshot.put("tlqExists", scalar(connection, "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = 'tlq'"));
        snapshot.put("targetExists", scalar(connection, "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = '" + DATABASE + "'"));
        snapshot.put("schemaDefaults", rows(connection, "SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME IN ('tlq', '" + DATABASE + "') ORDER BY SCHEMA_NAME", 3));
        snapshot.put("targetAccounts", scalar(connection, "SELECT COUNT(*) FROM mysql.user WHERE User IN ('tlq_prepare_rds','tlq_load_rds','tlq_query_rds')"));
        for (String role : ROLES) snapshot.put(role + "Secret", store.describe(name(role)) == null ? "ABSENT" : "PRESENT");
        snapshot.put("tls", tls(connection));
        return snapshot;
    }
    private static boolean compatible(String mode) {
        return java.util.Arrays.stream(mode.split(",")).noneMatch(m -> "NO_BACKSLASH_ESCAPES".equalsIgnoreCase(m.trim()));
    }
    private void initialize(Connection connection, State state) throws Exception {
        state.stage = "CHECK_CANONICAL_SQL_COMPATIBILITY";
        @SuppressWarnings("unchecked") var snapshot = (Map<String, Object>) state.evidence.get("inspection");
        require(Boolean.TRUE.equals(snapshot.get("canonicalSqlModeCompatible")));
        // Secrets are the durable, non-overwritable attempt record. All exist BEFORE any user is created.
        // A partial failure can leave an unused Secret but cannot lose an account's only generated password.
        for (String role : ROLES) {
            state.stage = "CREATE_SECRET_" + role.toUpperCase(java.util.Locale.ROOT);
            var credential = new DatabaseCredentials(user(role), passwords.get());
            require(credential.password.matches("[A-Za-z0-9!]{40,128}"));
            state.writes = true; state.attempted.add(name(role));
            String arn = store.create(role, credential, environment.get("INITIALIZATION_ID"));
            validateArn(role, arn); state.secretArns.put(role, arn); state.completed.add("SECRET:" + role);
            state.stage = "VERIFY_SECRET_PERSISTED_" + role.toUpperCase(java.util.Locale.ROOT);
            var persisted = ownedCredential(role);
            require(credential.username.equals(persisted.username) && credential.password.equals(persisted.password));
        }
        createDatabaseAndAccounts(connection, state, null);
    }
    private void createDatabaseAndAccounts(Connection connection, State state,
            Map<String, DatabaseCredentials> pinned) throws Exception {
        state.stage = "CREATE_ISOLATED_SCHEMA"; state.ddl = true;
        write(connection, "CREATE DATABASE `" + DATABASE + "` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci");
        state.completed.add("DATABASE");
        state.stage = "CREATE_EMPTY_CANONICAL_TABLES";
        for (String sql : RoundDatabase.statements().subList(0, 2)) {
            require(sql.startsWith("CREATE TABLE IF NOT EXISTS "));
            write(connection, sql.replace("CREATE TABLE IF NOT EXISTS ", "CREATE TABLE `" + DATABASE + "`."));
        }
        state.completed.add("TABLES");
        for (String role : ROLES) {
            state.stage = "CREATE_ACCOUNT_" + role.toUpperCase(java.util.Locale.ROOT);
            var credential = pinned == null ? ownedCredential(role) : pinned.get(role);
            try (var statement = connection.prepareStatement("CREATE USER '" + user(role) + "'@'%' IDENTIFIED WITH caching_sha2_password BY ? REQUIRE SSL")) {
                statement.setString(1, credential.password); statement.execute(); clean(connection, statement);
            }
            state.completed.add("ACCOUNT:" + role);
            state.stage = "GRANT_ACCOUNT_" + role.toUpperCase(java.util.Locale.ROOT);
            for (String sql : grants(role)) write(connection, sql);
            state.completed.add("GRANTS:" + role);
        }
        state.stage = "VERIFY_ACCOUNT_SSL_METADATA";
        for (String role : ROLES) {
            require("1".equals(scalar(connection, "SELECT COUNT(*) FROM mysql.user WHERE User = '" + user(role)
                + "' AND Host = '%' AND ssl_type = 'ANY' AND plugin = 'caching_sha2_password'")));
        }
        state.stage = "VERIFY_EMPTY_TABLES_AND_INDEXES";
        require("utf8mb4".equals(scalar(connection, "SELECT DEFAULT_CHARACTER_SET_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = '" + DATABASE + "'")));
        require("utf8mb4_0900_ai_ci".equals(scalar(connection, "SELECT DEFAULT_COLLATION_NAME FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = '" + DATABASE + "'")));
        for (String table : List.of("payments_raw", "loaded_destination_objects")) {
            require("0".equals(scalar(connection, "SELECT COUNT(*) FROM `" + DATABASE + "`.`" + table + "`")));
            require("InnoDB".equalsIgnoreCase(scalar(connection, "SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA = '"
                + DATABASE + "' AND TABLE_NAME = '" + table + "'")));
            require("utf8mb4_0900_ai_ci".equals(scalar(connection, "SELECT TABLE_COLLATION FROM information_schema.TABLES WHERE TABLE_SCHEMA = '"
                + DATABASE + "' AND TABLE_NAME = '" + table + "'")));
        }
        require("79".equals(scalar(connection, "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = '" + DATABASE + "' AND TABLE_NAME = 'payments_raw'")));
        require("0".equals(scalar(connection, "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = '" + DATABASE
            + "' AND CHARACTER_SET_NAME IS NOT NULL AND (CHARACTER_SET_NAME <> 'utf8mb4' OR COLLATION_NAME <> 'utf8mb4_0900_ai_ci')")));
        var indexes = rows(connection, "SELECT INDEX_NAME, COLUMN_NAME, COALESCE(CAST(SUB_PART AS CHAR),'FULL'), NON_UNIQUE FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = '"
            + DATABASE + "' AND TABLE_NAME = 'payments_raw' ORDER BY INDEX_NAME, SEQ_IN_INDEX", 4);
        require(new java.util.HashSet<>(indexes).equals(Set.of(List.of("PRIMARY", "id", "FULL", "0"),
            List.of("idx_payments_raw_recipient_state", "recipientState", "FULL", "1"),
            List.of("idx_payments_raw_teaching_hospital_name", "teachingHospitalName", "255", "1"))) && indexes.size() == 3);
        state.evidence.put("createdSchema", Map.of("characterSet", "utf8mb4", "collation", "utf8mb4_0900_ai_ci",
            "paymentsColumns", 79, "indexes", indexes, "bothTablesEmpty", true));
    }
    private Map<String, Object> recover(Map<String, Object> event, State state, boolean write) throws Exception {
        state.stage = "VALIDATE_RECOVERY_REQUEST";
        var keys = new java.util.HashSet<>(Set.of("operation", "initializationId", "prepareSecretArn", "prepareVersionId", "inspectionSha256"));
        if (write) keys.addAll(Set.of("approvedCharset", "approvedCollation", "acknowledgeDdlAutoCommit", "acknowledgeNoAutomaticRetry"));
        require(event.keySet().equals(keys) && RECOVERY_ID.equals(environment.get("INITIALIZATION_ID"))
            && RECOVERY_ID.equals(event.get("initializationId")) && PREPARE_ARN.equals(event.get("prepareSecretArn"))
            && PREPARE_VERSION.equals(event.get("prepareVersionId"))
            && event.get("inspectionSha256") instanceof String hash && hash.matches("[a-f0-9]{64}"));
        if (write) require(Boolean.TRUE.equals(event.get("acknowledgeDdlAutoCommit"))
            && Boolean.TRUE.equals(event.get("acknowledgeNoAutomaticRetry"))
            && "utf8mb4".equals(event.get("approvedCharset")) && "utf8mb4_0900_ai_ci".equals(event.get("approvedCollation")));
        state.stage = "RECOVERY_READ_MASTER";
        var master = store.read(MASTER); require("admin".equals(master.username));
        state.stage = "RECOVERY_CONNECT_ADMIN_TLS";
        try (var connection = connect(master, false)) {
            recoveryGuards(connection, event, state);
            state.stage = "RECOVERY_READ_PINNED_PREPARE";
            var prepare = store.readPinned(PREPARE_ARN, PREPARE_VERSION);
            require(user("prepare").equals(prepare.username) && prepare.password.matches("[A-Za-z0-9!]{40,128}"));
            state.secretArns.put("prepare", PREPARE_ARN);
            state.evidence.put("reusedPrepareVersionId", PREPARE_VERSION);
            if (!write) return result("RECOVERY_READY", state);
            state.stage = "RECOVERY_ACQUIRE_LOCK";
            require("1".equals(scalar(connection, "SELECT GET_LOCK('" + LOCK + "', 0)")));
            recoveryGuards(connection, event, state);
            Map<String, DatabaseCredentials> pinned = new LinkedHashMap<>();
            pinned.put("prepare", prepare);
            for (String role : List.of("load", "query")) {
                state.stage = "RECOVERY_CREATE_SECRET_" + role.toUpperCase(java.util.Locale.ROOT);
                require(store.describe(name(role)) == null);
                var credential = new DatabaseCredentials(user(role), passwords.get());
                require(credential.password.matches("[A-Za-z0-9!]{40,128}"));
                state.writes = true; state.attempted.add(name(role));
                String arn = store.create(role, credential, RECOVERY_ID);
                validateArn(role, arn); state.secretArns.put(role, arn); state.completed.add("SECRET:" + role);
                state.stage = "RECOVERY_VERIFY_SECRET_" + role.toUpperCase(java.util.Locale.ROOT);
                var meta = ownedVersion(role, arn);
                String version = meta.versions().keySet().iterator().next();
                var persisted = store.readPinned(arn, version);
                require(credential.username.equals(persisted.username) && credential.password.equals(persisted.password));
                pinned.put(role, persisted);
                state.evidence.put(role + "VersionId", version);
            }
            state.stage = "RECOVERY_RECHECK_BEFORE_DDL";
            require("0".equals(scalar(connection, "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = '" + DATABASE + "'")));
            require("0".equals(scalar(connection, "SELECT COUNT(*) FROM mysql.user WHERE User IN ('tlq_prepare_rds','tlq_load_rds','tlq_query_rds')")));
            ownedVersion("prepare", PREPARE_ARN);
            for (String role : List.of("load", "query")) {
                var meta = ownedVersion(role, state.secretArns.get(role));
                require(meta.versions().containsKey(state.evidence.get(role + "VersionId")));
            }
            createDatabaseAndAccounts(connection, state, pinned);
        }
        verifyApplications(state);
        return result("RECOVERED", state);
    }
    private Metadata ownedVersion(String role, String arn) {
        var meta = store.describe(name(role)); require(meta != null);
        validateArn(role, meta.arn());
        require(arn.equals(meta.arn()) && RECOVERY_ID.equals(meta.initializationId())
            && "tcss562-sync".equals(meta.project()) && !meta.rotating() && meta.versions().size() == 1);
        var entry = meta.versions().entrySet().iterator().next();
        require(entry.getValue().equals(List.of("AWSCURRENT")));
        if (role.equals("prepare")) require(PREPARE_VERSION.equals(entry.getKey()));
        return meta;
    }
    static String creationToken(String role, String id) {
        return UUID.nameUUIDFromBytes((id + ":" + role).getBytes(StandardCharsets.UTF_8)).toString();
    }
    private Map<String, Object> exactRecovery(Map<String, Object> event, State state, String op) throws Exception {
        boolean createQuery = "stageQuerySecret".equals(op);
        boolean ddl = "resumeExactRecovery".equals(op);
        state.stage = "EXACT_VALIDATE_REQUEST";
        var keys = new java.util.HashSet<>(Set.of("operation", "initializationId", "prepareSecretArn", "prepareVersionId",
            "loadSecretArn", "loadVersionId", "inspectionSha256", "acknowledgeExactReadAuthorization"));
        if (createQuery) keys.add("acknowledgeCreateQueryOnly");
        else keys.addAll(Set.of("querySecretArn", "queryVersionId", "queryCreationReceiptSha256"));
        if (ddl) keys.addAll(Set.of("approvedCharset", "approvedCollation", "acknowledgeDdlAutoCommit", "acknowledgeNoAutomaticRetry"));
        require(event.keySet().equals(keys) && RECOVERY_ID.equals(environment.get("INITIALIZATION_ID"))
            && RECOVERY_ID.equals(event.get("initializationId")) && PREPARE_ARN.equals(event.get("prepareSecretArn"))
            && PREPARE_VERSION.equals(event.get("prepareVersionId")) && LOAD_ARN.equals(event.get("loadSecretArn"))
            && LOAD_VERSION.equals(event.get("loadVersionId")) && Boolean.TRUE.equals(event.get("acknowledgeExactReadAuthorization"))
            && event.get("inspectionSha256") instanceof String hash && hash.matches("[a-f0-9]{64}"));
        Map<String, String> arns = new LinkedHashMap<>(Map.of("prepare", PREPARE_ARN, "load", LOAD_ARN));
        Map<String, String> versions = new LinkedHashMap<>(Map.of("prepare", PREPARE_VERSION, "load", LOAD_VERSION));
        if (createQuery) require(Boolean.TRUE.equals(event.get("acknowledgeCreateQueryOnly")));
        else {
            require(event.get("querySecretArn") instanceof String && event.get("queryVersionId") instanceof String
                && event.get("queryCreationReceiptSha256") instanceof String receipt && receipt.matches("[a-f0-9]{64}"));
            String queryArn = (String) event.get("querySecretArn"); validateArn("query", queryArn);
            require(creationToken("query", RECOVERY_ID).equals(event.get("queryVersionId")));
            arns.put("query", queryArn); versions.put("query", (String) event.get("queryVersionId"));
            state.evidence.put("queryCreationReceiptSha256", event.get("queryCreationReceiptSha256"));
        }
        if (ddl) require(Boolean.TRUE.equals(event.get("acknowledgeDdlAutoCommit"))
            && Boolean.TRUE.equals(event.get("acknowledgeNoAutomaticRetry")) && "utf8mb4".equals(event.get("approvedCharset"))
            && "utf8mb4_0900_ai_ci".equals(event.get("approvedCollation")));
        state.evidence.put("applicationSecretArns", Map.copyOf(arns));
        state.evidence.put("reusedSecretArns", Map.copyOf(arns));
        state.evidence.put("pinnedSecretVersions", Map.copyOf(versions));
        state.stage = "EXACT_READ_MASTER";
        var master = store.read(MASTER); require("admin".equals(master.username));
        state.stage = "EXACT_CONNECT_ADMIN_TLS";
        try (var connection = connect(master, false)) {
            exactGuards(connection, event, state, arns, versions, createQuery);
            if (createQuery || ddl) {
                state.stage = "EXACT_ACQUIRE_LOCK";
                require("1".equals(scalar(connection, "SELECT GET_LOCK('" + LOCK + "', 0)")));
                exactGuards(connection, event, state, arns, versions, createQuery);
            }
            Map<String, DatabaseCredentials> credentials = new LinkedHashMap<>();
            for (String role : ROLES) {
                if (!arns.containsKey(role)) continue;
                state.stage = "EXACT_READ_PINNED_" + role.toUpperCase(java.util.Locale.ROOT);
                var credential = store.readPinned(arns.get(role), versions.get(role));
                require(user(role).equals(credential.username) && credential.password.matches("[A-Za-z0-9!]{40,128}"));
                credentials.put(role, credential);
            }
            if (createQuery) {
                state.stage = "EXACT_CREATE_QUERY_ONLY";
                require(store.describe(name("query")) == null);
                var credential = new DatabaseCredentials(user("query"), passwords.get());
                require(credential.password.matches("[A-Za-z0-9!]{40,128}"));
                state.writes = true; state.attempted.add(name("query"));
                var created = store.createRecorded("query", credential, RECOVERY_ID);
                validateArn("query", created.arn());
                require(creationToken("query", RECOVERY_ID).equals(created.versionId()));
                state.secretArns.put("query", created.arn()); state.completed.add("SECRET:query");
                state.evidence.put("queryCreatedArn", created.arn()); state.evidence.put("queryCreatedVersionId", created.versionId());
                state.evidence.put("administratorExactAuthorizationRequired", true);
                state.stage = "AWAIT_QUERY_EXACT_AUTHORIZATION";
                // Deliberately no DescribeSecret/GetSecretValue/DDL after CreateSecret acknowledgement.
                return result("QUERY_CREATED_AWAITING_EXACT_AUTHORIZATION", state);
            }
            if (!ddl) { state.stage = "EXACT_READ_ONLY_COMPLETE"; return result("EXACT_RECOVERY_READY", state); }
            exactGuards(connection, event, state, arns, versions, false);
            state.writes = true;
            createDatabaseAndAccounts(connection, state, credentials);
            verifyApplications(state, credentials);
            return result("EXACT_RECOVERED", state);
        }
    }
    private void exactGuards(Connection connection, Map<String, Object> event, State state,
            Map<String, String> arns, Map<String, String> versions, boolean queryAbsent) throws Exception {
        state.stage = "EXACT_INSPECT_GUARDS";
        var snapshot = inspect(connection); state.evidence.put("inspection", snapshot);
        require("1".equals(snapshot.get("tlqExists")) && "0".equals(snapshot.get("targetExists"))
            && "0".equals(snapshot.get("targetAccounts")) && Boolean.TRUE.equals(snapshot.get("canonicalSqlModeCompatible")));
        var normalized = new TreeMap<>(snapshot);
        for (String role : ROLES) {
            require((role.equals("query") && queryAbsent ? "ABSENT" : "PRESENT").equals(snapshot.get(role + "Secret")));
            normalized.put(role + "Secret", "ABSENT");
            if (arns.containsKey(role)) {
                state.stage = "EXACT_VALIDATE_METADATA_" + role.toUpperCase(java.util.Locale.ROOT);
                require(ownedVersion(role, arns.get(role)).versions().containsKey(versions.get(role)));
            }
        }
        state.stage = "EXACT_BASELINE_FINGERPRINT";
        String baseline = digest(normalized); state.evidence.put("recoveryBaselineSha256", baseline);
        require(baseline.equals(event.get("inspectionSha256")));
    }
    private void recoveryGuards(Connection connection, Map<String, Object> event, State state) throws Exception {
        state.stage = "RECOVERY_INSPECT_GUARDS";
        var snapshot = inspect(connection);
        state.evidence.put("inspection", snapshot);
        require("1".equals(snapshot.get("tlqExists")) && "0".equals(snapshot.get("targetExists"))
            && "0".equals(snapshot.get("targetAccounts")) && Boolean.TRUE.equals(snapshot.get("canonicalSqlModeCompatible"))
            && "PRESENT".equals(snapshot.get("prepareSecret")) && "ABSENT".equals(snapshot.get("loadSecret"))
            && "ABSENT".equals(snapshot.get("querySecret")));
        var normalized = new TreeMap<>(snapshot);
        normalized.put("prepareSecret", "ABSENT");
        String fingerprint = digest(normalized);
        state.evidence.put("recoveryBaselineSha256", fingerprint);
        require(fingerprint.equals(event.get("inspectionSha256")));
        state.stage = "RECOVERY_VALIDATE_PREPARE_METADATA";
        ownedVersion("prepare", PREPARE_ARN);
    }
    static List<String> grants(String role) {
        return switch (role) {
            case "prepare" -> List.of("GRANT CREATE, DROP ON `" + DATABASE + "`.`payments_raw` TO 'tlq_prepare_rds'@'%'",
                "GRANT CREATE, DROP ON `" + DATABASE + "`.`loaded_destination_objects` TO 'tlq_prepare_rds'@'%'");
            case "load" -> List.of("GRANT SELECT, INSERT ON `" + DATABASE + "`.`payments_raw` TO 'tlq_load_rds'@'%'");
            case "query" -> List.of("GRANT SELECT ON `" + DATABASE + "`.`payments_raw` TO 'tlq_query_rds'@'%'");
            default -> throw new IllegalArgumentException("Invalid fixed role");
        };
    }
    private DatabaseCredentials ownedCredential(String role) {
        var meta = store.describe(name(role)); require(meta != null);
        validateArn(role, meta.arn());
        require(environment.get("INITIALIZATION_ID").equals(meta.initializationId()));
        var credential = store.read(meta.arn()); require(user(role).equals(credential.username)); return credential;
    }
    private static void validateArn(String role, String arn) {
        require(arn != null && arn.matches(java.util.regex.Pattern.quote(PREFIX + name(role) + "-") + "[A-Za-z0-9]{6}"));
    }
    private void verifyApplications(State state) throws Exception { verifyApplications(state, null); }
    private void verifyApplications(State state, Map<String, DatabaseCredentials> pinned) throws Exception {
        Map<String, Object> sessions = new LinkedHashMap<>();
        for (String role : ROLES) {
            state.stage = "VERIFY_APPLICATION_" + role.toUpperCase(java.util.Locale.ROOT);
            try (var connection = connect(pinned == null ? ownedCredential(role) : pinned.get(role), true)) {
                require(DATABASE.equals(connection.getCatalog()));
                require((user(role) + "@%").equals(scalar(connection, "SELECT CURRENT_USER()")));
                require("8.4.11".equals(scalar(connection, "SELECT VERSION()")));
                require(compatible(scalar(connection, "SELECT @@SESSION.sql_mode")));
                require("NONE".equals(scalar(connection, "SELECT CURRENT_ROLE()")));
                require("0".equals(scalar(connection, "SELECT COUNT(*) FROM information_schema.APPLICABLE_ROLES")));
                for (String table : List.of("USER_PRIVILEGES", "SCHEMA_PRIVILEGES", "COLUMN_PRIVILEGES")) {
                    String extra = table.equals("USER_PRIVILEGES") ? " AND (PRIVILEGE_TYPE <> 'USAGE' OR IS_GRANTABLE <> 'NO')" : "";
                    require("0".equals(scalar(connection, "SELECT COUNT(*) FROM information_schema." + table
                        + " WHERE GRANTEE = '\\'" + user(role) + "\\'@\\'%\\''" + extra)));
                }
                var actual = rows(connection, "SELECT TABLE_SCHEMA, TABLE_NAME, PRIVILEGE_TYPE, IS_GRANTABLE FROM information_schema.TABLE_PRIVILEGES WHERE GRANTEE = '\\'"
                    + user(role) + "\\'@\\'%\\'' ORDER BY TABLE_NAME, PRIVILEGE_TYPE", 4);
                Set<List<String>> expected = new java.util.HashSet<>();
                if (role.equals("prepare")) for (String table : List.of("payments_raw", "loaded_destination_objects"))
                    for (String privilege : List.of("CREATE", "DROP")) expected.add(List.of(DATABASE, table, privilege, "NO"));
                else for (String privilege : role.equals("load") ? List.of("SELECT", "INSERT") : List.of("SELECT"))
                    expected.add(List.of(DATABASE, "payments_raw", privilege, "NO"));
                require(new java.util.HashSet<>(actual).equals(expected) && actual.size() == expected.size());
                verifyGrantStatements(connection, user(role), expected);
                if (!role.equals("prepare")) require("0".equals(scalar(connection, "SELECT COUNT(*) FROM `" + DATABASE + "`.`payments_raw`")));
                // CREATE/DROP-only Prepare does not receive SELECT on the tracking table just for verification.
                sessions.put(role, Map.of("tls", tls(connection), "sql_mode", scalar(connection, "SELECT @@SESSION.sql_mode"),
                    "character_set_client", scalar(connection, "SELECT @@SESSION.character_set_client"),
                    "character_set_connection", scalar(connection, "SELECT @@SESSION.character_set_connection"),
                    "collation_connection", scalar(connection, "SELECT @@SESSION.collation_connection"),
                    "time_zone", scalar(connection, "SELECT @@SESSION.time_zone"), "minimumGrantsVerified", true));
            }
        }
        state.evidence.put("applicationSessions", sessions); state.stage = "COMPLETE";
    }
    private static void verifyGrantStatements(Connection connection, String user, Set<List<String>> expected) throws SQLException {
        // MySQL has no INFORMATION_SCHEMA.ROUTINE_PRIVILEGES table. SHOW GRANTS
        // also catches routine, role, proxy and dynamic grants not covered by the table view.
        Set<List<String>> actual = new java.util.HashSet<>(); int usage = 0;
        String recipient = " TO `" + user + "`@`%`";
        for (var row : rows(connection, "SHOW GRANTS FOR CURRENT_USER", 1)) {
            String grant = row.getFirst();
            if (grant.equals("GRANT USAGE ON *.*" + recipient) || grant.equals("GRANT USAGE ON *.*" + recipient + " REQUIRE SSL")) {
                usage++; continue;
            }
            require(grant.endsWith(recipient));
            var matcher = java.util.regex.Pattern.compile("GRANT ([A-Z, ]+) ON `([A-Za-z0-9_]+)`\\.`([A-Za-z0-9_]+)`" + java.util.regex.Pattern.quote(recipient)).matcher(grant);
            require(matcher.matches());
            for (String privilege : matcher.group(1).split(",")) require(actual.add(List.of(matcher.group(2), matcher.group(3), privilege.trim(), "NO")));
        }
        require(usage == 1 && actual.equals(expected));
    }
    private static List<List<String>> rows(Connection connection, String sql, int columns) throws SQLException {
        require(sql.startsWith("SELECT ") || sql.startsWith("SHOW "));
        List<List<String>> result = new ArrayList<>();
        try (var statement = connection.createStatement(); var rows = statement.executeQuery(sql)) {
            while (rows.next()) {
                List<String> values = new ArrayList<>();
                for (int i = 1; i <= columns; i++) { String value = rows.getString(i); require(value != null && value.length() <= 4096); values.add(value); }
                result.add(List.copyOf(values)); require(result.size() <= 100);
            }
            clean(connection, statement);
        }
        return result;
    }
    private static String scalar(Connection connection, String sql) throws SQLException {
        var result = rows(connection, sql, 1); require(result.size() == 1); return result.getFirst().getFirst();
    }
    private static String nullableScalar(Connection connection, String sql) throws SQLException {
        require(sql.equals("SELECT @@SESSION.character_set_results"));
        try (var statement = connection.createStatement(); var result = statement.executeQuery(sql)) {
            require(result.next()); String value = result.getString(1);
            require(value == null || value.length() <= 4096); require(!result.next()); clean(connection, statement);
            return value; // Preserve SQL NULL, do not invent an effective charset.
        }
    }
    private static Map<String, String> tls(Connection connection) throws SQLException {
        Map<String, String> tls = new TreeMap<>();
        for (var row : rows(connection, "SHOW SESSION STATUS WHERE Variable_name IN ('Ssl_version','Ssl_cipher')", 2)) tls.put(row.get(0), row.get(1));
        require(Set.of("TLSv1.2", "TLSv1.3").contains(tls.get("Ssl_version")) && tls.get("Ssl_cipher") != null && !tls.get("Ssl_cipher").isBlank());
        return tls;
    }
    private static void write(Connection connection, String sql) throws SQLException {
        require(sql.startsWith("CREATE DATABASE `" + DATABASE + "`") || sql.startsWith("CREATE TABLE `" + DATABASE + "`.") || sql.startsWith("GRANT "));
        try (var statement = connection.createStatement()) { statement.execute(sql); clean(connection, statement); }
    }
    private static void clean(Connection connection, java.sql.Statement statement) throws SQLException {
        if (statement.getWarnings() != null || connection.getWarnings() != null) throw new SQLException("Administrator operation warning; stop");
    }
    static String digest(Object value) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(JSON.writeValueAsBytes(value)));
    }
    private static void require(boolean condition) { if (!condition) throw new IllegalStateException("Administrator precondition failed"); }
    private Map<String, Object> result(String status, State state) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("status", status); out.put("stage", state.stage); out.put("database", DATABASE);
        out.put("retryable", false); out.put("writesMayHaveCommitted", state.writes); out.put("ddlMayHaveCommitted", state.ddl);
        String id = environment.getOrDefault("INITIALIZATION_ID", "");
        out.put("initializationId", id.matches("[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}") ? id : "UNSET");
        out.put("attemptedSecretNames", List.copyOf(state.attempted)); out.put("createdSecretArns", Map.copyOf(state.secretArns));
        if (state.evidence.containsKey("reusedPrepareVersionId")) {
            var created = new LinkedHashMap<>(state.secretArns); created.remove("prepare");
            out.put("createdSecretArns", Map.copyOf(created));
            out.put("applicationSecretArns", Map.copyOf(state.secretArns));
            out.put("reusedSecretArns", Map.of("prepare", PREPARE_ARN));
        }
        out.put("completedStages", List.copyOf(state.completed)); out.putAll(state.evidence);
        return out;
    }
    static final class AwsStore implements Store {
        private SecretsManagerClient client() {
            return SecretsManagerClient.builder().region(Region.US_EAST_2).httpClientBuilder(UrlConnectionHttpClient.builder())
                .overrideConfiguration(ClientOverrideConfiguration.builder().apiCallTimeout(java.time.Duration.ofSeconds(8))
                    .apiCallAttemptTimeout(java.time.Duration.ofSeconds(6))
                    .retryStrategy(StandardRetryStrategy.builder().maxAttempts(1).build()).build()).build();
        }
        @Override public Metadata describe(String name) {
            require(ROLES.stream().anyMatch(r -> name(r).equals(name)));
            try (var client = client()) {
                var result = client.describeSecret(r -> r.secretId(name));
                require(result.deletedDate() == null);
                String id = result.tags().stream().filter(t -> "InitializationId".equals(t.key())).map(Tag::value).findFirst().orElse("");
                String project = result.tags().stream().filter(t -> "Project".equals(t.key())).map(Tag::value).findFirst().orElse("");
                return new Metadata(result.arn(), id, project, result.versionIdsToStages(), Boolean.TRUE.equals(result.rotationEnabled()));
            } catch (ResourceNotFoundException missing) { return null; }
            catch (SecretsManagerException failure) { throw new SafeSecretFailure(failure); }
            catch (Exception failure) { throw new IllegalStateException("Secret metadata unavailable"); }
        }
        @Override public DatabaseCredentials read(String arn) {
            require(MASTER.equals(arn) || ROLES.stream().anyMatch(r -> arn.matches(java.util.regex.Pattern.quote(PREFIX + name(r) + "-") + "[A-Za-z0-9]{6}")));
            return new SecretCredentials(arn, "us-east-2", 0, SecretCredentials::readAws, System::nanoTime).get();
        }
        @Override public String create(String role, DatabaseCredentials credential, String initializationId) {
            return createRecorded(role, credential, initializationId).arn();
        }
        @Override public CreatedSecret createRecorded(String role, DatabaseCredentials credential, String initializationId) {
            require(user(role).equals(credential.username));
            try (var client = client()) {
                String payload = JSON.writeValueAsString(Map.of("username", credential.username, "password", credential.password));
                String token = creationToken(role, initializationId);
                var response = client.createSecret(r -> r.name(name(role)).secretString(payload).clientRequestToken(token)
                    .kmsKeyId("alias/aws/secretsmanager").tags(Tag.builder().key("Project").value("tcss562-sync").build(),
                        Tag.builder().key("InitializationId").value(initializationId).build()));
                return new CreatedSecret(response.arn(), response.versionId());
            } catch (Exception failure) { throw new IllegalStateException("Secret creation outcome requires reconciliation"); }
        }
        @Override public DatabaseCredentials readPinned(String arn, String version) {
            require(ROLES.stream().anyMatch(r -> arn.matches(java.util.regex.Pattern.quote(PREFIX + name(r) + "-") + "[A-Za-z0-9]{6}")));
            require(version != null && version.matches("[a-f0-9-]{36}"));
            final String payload;
            try (var client = client()) {
                var response = client.getSecretValue(r -> r.secretId(arn).versionId(version).versionStage("AWSCURRENT"));
                require(version.equals(response.versionId()) && arn.equals(response.arn()));
                payload = response.secretString();
            } catch (SecretsManagerException failure) { throw new SafeSecretFailure(failure); }
            catch (Exception failure) { throw new IllegalStateException("Pinned Secret read failed"); }
            return new SecretCredentials(arn, "us-east-2", 0, (id, region) -> payload, System::nanoTime).get();
        }
    }
}
