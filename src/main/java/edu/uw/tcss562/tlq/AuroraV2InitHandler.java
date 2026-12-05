package edu.uw.tcss562.tlq;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;
import java.sql.Connection;
import java.sql.SQLException;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.Set;

/** One-time administrator bootstrap for v2 only; never retries, resets, or changes old users/data. */
public final class AuroraV2InitHandler implements RequestHandler<Map<String, Object>, Map<String, Object>> {
    static final String HOST = "tcss562-sync-aurora.cluster-cj6ke4cew4eg.us-east-2.rds.amazonaws.com";
    static final String PREFIX = "arn:aws:secretsmanager:us-east-2:803964124311:secret:";
    private final Map<String, String> environment;
    private final SecretCredentials.Reader reader;
    private final MysqlConnectionFactory.Connector connector;

    public AuroraV2InitHandler() { this(System.getenv(), SecretCredentials::readAws, java.sql.DriverManager::getConnection); }
    AuroraV2InitHandler(Map<String, String> environment, SecretCredentials.Reader reader, MysqlConnectionFactory.Connector connector) {
        this.environment = environment; this.reader = reader; this.connector = connector;
    }

    @Override public Map<String, Object> handleRequest(Map<String, Object> event, Context context) {
        String stage = "VALIDATE_REQUEST";
        boolean ddlStarted = false;
        try {
            boolean verify = event != null && "verify-v2".equals(event.get("operation"));
            boolean initialize = event != null && "initialize-v2".equals(event.get("operation"))
                && Boolean.TRUE.equals(event.get("acknowledgeDdlAutoCommit")) && event.size() == 2;
            if ((!verify && !initialize) || (verify && event.size() != 1)) return result("REJECTED", stage, false);
            stage = "VALIDATE_CONFIGURATION";
            validateConfiguration(!verify);
            if (verify) return verifyApplications();

            stage = "READ_INITIALIZATION_SECRETS";
            var master = credential("MASTER_SECRET_ARN", "tlq_admin");
            var prepare = credential("PREPARE_SECRET_ARN", "tlq_prepare_v2");
            var creates = RoundDatabase.statements().subList(0, 2);
            stage = "CONNECT_ADMIN";
            try (var connection = connect(master, false)) {
                stage = "CHECK_ADMIN_AND_ENGINE";
                try (var statement = connection.createStatement();
                     var rows = statement.executeQuery("SELECT CURRENT_USER(), @@default_storage_engine, @@sql_mode")) {
                    require(rows.next() && "tlq_admin@%".equals(rows.getString(1)) && "InnoDB".equalsIgnoreCase(rows.getString(2)));
                    require(!List.of(rows.getString(3).split(",")).contains("NO_BACKSLASH_ESCAPES"));
                }
                stage = "CHECK_V2_NAMES_UNUSED";
                if (count(connection, "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = ?", RoundDatabase.CLOUD_DATABASE) != 0
                        || count(connection, "SELECT COUNT(*) FROM mysql.user WHERE User = ?", "tlq_prepare_v2") != 0) {
                    return result("STOP_EXISTING_OBJECT", stage, false);
                }
                stage = "CHECK_EXISTING_APPLICATION_USERS";
                for (String user : List.of("tlq_load", "tlq_query")) {
                    if (count(connection, "SELECT COUNT(*) FROM mysql.user WHERE User = ? AND Host = '%' AND ssl_type = 'ANY'", user) != 1) {
                        return result("STOP_APPLICATION_USER_MISMATCH", stage, false);
                    }
                }
                stage = "CREATE_V2_DATABASE_AND_TABLES";
                ddlStarted = true;
                execute(connection, "CREATE DATABASE `tcss562_sync_v2` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci");
                for (String sql : creates) execute(connection, sql.replace("CREATE TABLE IF NOT EXISTS ",
                    "CREATE TABLE IF NOT EXISTS `tcss562_sync_v2`."));
                stage = "CREATE_PREPARATION_USER";
                try (var statement = connection.prepareStatement("CREATE USER 'tlq_prepare_v2'@'%' IDENTIFIED BY ? REQUIRE SSL")) {
                    statement.setString(1, prepare.password);
                    statement.execute();
                    require(statement.getWarnings() == null && connection.getWarnings() == null);
                }
                stage = "GRANT_V2_TABLE_PRIVILEGES";
                execute(connection, "GRANT CREATE, DROP ON `tcss562_sync_v2`.`payments_raw` TO 'tlq_prepare_v2'@'%'");
                execute(connection, "GRANT CREATE, DROP ON `tcss562_sync_v2`.`loaded_destination_objects` TO 'tlq_prepare_v2'@'%'");
                execute(connection, "GRANT SELECT, INSERT ON `tcss562_sync_v2`.`payments_raw` TO 'tlq_load'@'%'");
                execute(connection, "GRANT SELECT ON `tcss562_sync_v2`.`payments_raw` TO 'tlq_query'@'%'");
                stage = "VERIFY_NEW_TABLES_EMPTY";
                for (String table : List.of("payments_raw", "loaded_destination_objects")) {
                    try (var statement = connection.createStatement();
                         var rows = statement.executeQuery("SELECT COUNT(*) FROM `tcss562_sync_v2`.`" + table + "`")) {
                        require(rows.next() && rows.getLong(1) == 0);
                    }
                }
            }
            return result("INITIALIZED", "COMPLETE", true);
        } catch (Exception failure) {
            // Never return raw SDK/JDBC exceptions, SQL, credentials, or stack traces.
            return result("FAILED", stage, ddlStarted);
        }
    }

    private void validateConfiguration(boolean initialize) {
        require(HOST.equals(environment.get("DB_HOST")) && RoundDatabase.CLOUD_DATABASE.equals(environment.get("DB_NAME"))
            && "payments_raw".equals(environment.get("DB_TABLE")) && "us-east-2".equals(environment.get("AWS_REGION"))
            && "tcss562-sync-init".equals(environment.get("AWS_LAMBDA_FUNCTION_NAME"))
            && "VERIFY_IDENTITY".equals(environment.getOrDefault("DB_SSL_MODE", "VERIFY_IDENTITY")));
        require(!environment.containsKey("DB_PASSWORD") && !environment.containsKey("DB_USER") && !environment.containsKey("DB_SECRET_ARN"));
        require(environment.getOrDefault("PREPARE_SECRET_ARN", "").matches(java.util.regex.Pattern.quote(PREFIX) + "tcss562-sync/prepare-v2-[A-Za-z0-9]{6}"));
        require((PREFIX + "tcss562-sync/load-uAT5Wu").equals(environment.get("LOAD_SECRET_ARN")));
        require((PREFIX + "tcss562-sync/query-j7vk3K").equals(environment.get("QUERY_SECRET_ARN")));
        if (initialize) require(environment.getOrDefault("MASTER_SECRET_ARN", "").matches(
            java.util.regex.Pattern.quote(PREFIX) + "rds!cluster-[A-Za-z0-9-]+"));
    }

    private Map<String, Object> verifyApplications() {
        String stage = "VERIFY_PREPARATION_ACCOUNT";
        try {
            verifyAccount("PREPARE_SECRET_ARN", "tlq_prepare_v2", Set.of("payments_raw:CREATE", "payments_raw:DROP",
                "loaded_destination_objects:CREATE", "loaded_destination_objects:DROP"), true);
            stage = "VERIFY_LOAD_ACCOUNT";
            verifyAccount("LOAD_SECRET_ARN", "tlq_load", Set.of("payments_raw:SELECT", "payments_raw:INSERT"), false);
            stage = "VERIFY_QUERY_ACCOUNT";
            verifyAccount("QUERY_SECRET_ARN", "tlq_query", Set.of("payments_raw:SELECT"), false);
            return result("VERIFIED", "COMPLETE", false);
        } catch (Exception failure) { return result("FAILED", stage, false); }
    }

    private void verifyAccount(String key, String user, Set<String> expected, boolean prepare) throws SQLException {
        try (var connection = connect(credential(key, user), true)) {
            connection.setReadOnly(true);
            require(RoundDatabase.CLOUD_DATABASE.equals(connection.getCatalog()));
            try (var statement = connection.createStatement(); var rows = statement.executeQuery("SELECT CURRENT_USER(), DATABASE()")) {
                require(rows.next() && (user + "@%").equals(rows.getString(1)) && RoundDatabase.CLOUD_DATABASE.equals(rows.getString(2)));
            }
            Set<String> grants = new HashSet<>();
            String sql = "SELECT TABLE_SCHEMA, TABLE_NAME, PRIVILEGE_TYPE, IS_GRANTABLE FROM information_schema.TABLE_PRIVILEGES WHERE GRANTEE = ?"
                + (prepare ? "" : " AND TABLE_SCHEMA = ?");
            try (var statement = connection.prepareStatement(sql)) {
                statement.setString(1, "'" + user + "'@'%'");
                if (!prepare) statement.setString(2, RoundDatabase.CLOUD_DATABASE);
                try (var rows = statement.executeQuery()) {
                    while (rows.next()) {
                        require(RoundDatabase.CLOUD_DATABASE.equals(rows.getString(1)) && "NO".equals(rows.getString(4)));
                        require(grants.add(rows.getString(2) + ":" + rows.getString(3)));
                    }
                }
            }
            require(grants.equals(expected));
            if (prepare) {
                require(count(connection, "SELECT COUNT(*) FROM information_schema.SCHEMA_PRIVILEGES WHERE GRANTEE = ?", "'tlq_prepare_v2'@'%'") == 0);
                require(count(connection, "SELECT COUNT(*) FROM information_schema.USER_PRIVILEGES WHERE GRANTEE = ? AND (PRIVILEGE_TYPE <> 'USAGE' OR IS_GRANTABLE <> 'NO')", "'tlq_prepare_v2'@'%'") == 0);
            } else {
                try (var statement = connection.createStatement(); var rows = statement.executeQuery("SELECT COUNT(*) FROM `tcss562_sync_v2`.`payments_raw`")) {
                    require(rows.next() && rows.getLong(1) == 0);
                }
            }
        }
    }

    private DatabaseCredentials credential(String key, String expectedUser) {
        var secret = new SecretCredentials(environment.get(key), "us-east-2", 0, reader, System::nanoTime).get();
        require(expectedUser.equals(secret.username));
        return secret;
    }

    private Connection connect(DatabaseCredentials credential, boolean selectDatabase) throws SQLException {
        Properties properties = new Properties();
        properties.setProperty("user", credential.username); properties.setProperty("password", credential.password);
        properties.setProperty("sslMode", "VERIFY_IDENTITY"); properties.setProperty("autoReconnect", "false");
        properties.setProperty("autoReconnectForPools", "false"); properties.setProperty("connectTimeout", "5000");
        properties.setProperty("socketTimeout", "20000"); properties.setProperty("useServerPrepStmts", "false");
        try { return connector.connect("jdbc:mysql://" + HOST + ":3306/" + (selectDatabase ? RoundDatabase.CLOUD_DATABASE : ""), properties); }
        finally { properties.clear(); }
    }

    private static long count(Connection connection, String sql, String value) throws SQLException {
        try (var statement = connection.prepareStatement(sql)) {
            statement.setString(1, value);
            try (var rows = statement.executeQuery()) { require(rows.next()); return rows.getLong(1); }
        }
    }
    private static void execute(Connection connection, String sql) throws SQLException {
        try (var statement = connection.createStatement()) {
            statement.execute(sql);
            require(statement.getWarnings() == null && connection.getWarnings() == null);
        }
    }
    private static void require(boolean condition) { if (!condition) throw new IllegalStateException("V2 initialization precondition failed"); }
    private static Map<String, Object> result(String status, String stage, boolean partial) {
        return Map.of("status", status, "stage", stage, "database", RoundDatabase.CLOUD_DATABASE,
            "ddlMayHaveCommitted", partial, "retryable", false);
    }
}
