package edu.uw.tcss562.tlq;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;
import java.nio.charset.StandardCharsets;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.Map;
import java.util.Properties;

/** Temporary, directly invoked initializer. DDL is not atomic and is never retried. */
public final class AuroraInitHandler implements RequestHandler<Map<String, Object>, Map<String, Object>> {
    private final Map<String, String> environment;
    private final SecretCredentials.Reader reader;
    private final MysqlConnectionFactory.Connector connector;

    public AuroraInitHandler() {
        this(System.getenv(), SecretCredentials::readAws, DriverManager::getConnection);
    }

    AuroraInitHandler(Map<String, String> environment, SecretCredentials.Reader reader,
            MysqlConnectionFactory.Connector connector) {
        this.environment = environment;
        this.reader = reader;
        this.connector = connector;
    }

    @Override public Map<String, Object> handleRequest(Map<String, Object> event, Context context) {
        String stage = "VALIDATE_REQUEST";
        boolean ddlStarted = false;
        try {
            boolean verifyOnly = event != null && "verify".equals(event.get("operation"));
            if (!verifyOnly && (event == null || !"initialize".equals(event.get("operation"))
                    || !Boolean.TRUE.equals(event.get("acknowledgeDdlAutoCommit")))) {
                return result("REJECTED", stage, false);
            }
            stage = "READ_CONFIGURATION";
            String host = environment.getOrDefault("DB_HOST", "");
            if (!host.matches("[A-Za-z0-9.-]+") || !"tcss562_sync".equals(environment.get("DB_NAME"))
                    || !"payments_raw".equals(environment.get("DB_TABLE"))) throw new IllegalStateException();
            if (verifyOnly) {
                stage = "VERIFY_APPLICATION_CONNECTIONS";
                for (String key : java.util.List.of("LOAD_SECRET_ARN", "QUERY_SECRET_ARN")) {
                    var factory = MysqlConnectionFactory.fromEnvironment(Map.of("DB_HOST", host,
                        "DB_NAME", "tcss562_sync", "DB_TABLE", "payments_raw", "DB_SECRET_ARN", environment.get(key)),
                        reader, System::nanoTime, connector);
                    try (var connection = factory.open(); var statement = connection.prepareStatement(
                            "SELECT COUNT(*) FROM `payments_raw` WHERE `run_id` = ?")) {
                        statement.setString(1, "__TLQ_SCHEMA_PREFLIGHT_ONLY__");
                        try (var rows = statement.executeQuery()) {
                            if (!rows.next()) throw new SQLException();
                        }
                    }
                }
                return result("VERIFIED", "COMPLETE", false);
            }
            stage = "READ_CREDENTIALS";
            var master = credential("MASTER_SECRET_ARN");
            var load = credential("LOAD_SECRET_ARN");
            var query = credential("QUERY_SECRET_ARN");
            if (!"tlq_admin".equals(master.username) || !"tlq_load".equals(load.username)
                    || !"tlq_query".equals(query.username)) throw new IllegalStateException();
            String sql;
            try (var input = AuroraInitHandler.class.getResourceAsStream("/aurora/schema.sql")) {
                if (input == null) throw new IllegalStateException();
                sql = new String(input.readAllBytes(), StandardCharsets.UTF_8);
            }
            stage = "CONNECT_ADMIN";
            try (var connection = connect(host, master)) {
                stage = "CHECK_NAMES_UNUSED";
                try (var check = connection.prepareStatement(
                        "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = ?")) {
                    check.setString(1, "tcss562_sync");
                    try (var rows = check.executeQuery()) {
                        if (!rows.next() || rows.getInt(1) != 0) return result("STOP_EXISTING_OBJECT", stage, false);
                    }
                }
                try (var check = connection.prepareStatement("SELECT COUNT(*) FROM mysql.user WHERE User IN (?, ?)")) {
                    check.setString(1, "tlq_load"); check.setString(2, "tlq_query");
                    try (var rows = check.executeQuery()) {
                        if (!rows.next() || rows.getInt(1) != 0) return result("STOP_EXISTING_OBJECT", stage, false);
                    }
                }
                stage = "CREATE_SCHEMA";
                ddlStarted = true;
                // Each successful DDL may commit independently. Never claim rollback on failure.
                try (var statement = connection.createStatement()) {
                    for (String command : sql.split(";")) {
                        if (!command.isBlank()) statement.execute(command);
                    }
                }
                stage = "CREATE_LOAD_USER";
                createUser(connection, "tlq_load", load.password);
                stage = "CREATE_QUERY_USER";
                createUser(connection, "tlq_query", query.password);
                stage = "GRANT_APPLICATION_PRIVILEGES";
                try (var statement = connection.createStatement()) {
                    statement.execute("GRANT SELECT, INSERT ON `tcss562_sync`.`payments_raw` TO 'tlq_load'@'%'");
                    statement.execute("GRANT SELECT ON `tcss562_sync`.`payments_raw` TO 'tlq_query'@'%'");
                }
            }
            return result("INITIALIZED", "COMPLETE", true);
        } catch (Exception exception) {
            // No raw SDK/JDBC exceptions, secret contents, SQL, or stack traces leave this handler.
            return result("FAILED", stage, ddlStarted);
        }
    }

    private DatabaseCredentials credential(String key) {
        String arn = environment.getOrDefault(key, "");
        if (!arn.matches("arn:aws:secretsmanager:us-east-2:[0-9]{12}:secret:[A-Za-z0-9/_+=.@!-]+")) {
            throw new IllegalStateException();
        }
        return new SecretCredentials(arn, "us-east-2", 0, reader, System::nanoTime).get();
    }

    private Connection connect(String host, DatabaseCredentials credentials) throws SQLException {
        Properties properties = new Properties();
        properties.setProperty("user", credentials.username);
        properties.setProperty("password", credentials.password);
        properties.setProperty("sslMode", "VERIFY_IDENTITY");
        properties.setProperty("autoReconnect", "false");
        properties.setProperty("connectTimeout", "5000");
        properties.setProperty("socketTimeout", "20000");
        // Client-side binding supports account DDL without interpolating unescaped passwords.
        properties.setProperty("useServerPrepStmts", "false");
        try { return connector.connect("jdbc:mysql://" + host + ":3306/", properties); }
        finally { properties.clear(); }
    }

    private static void createUser(Connection connection, String user, String password) throws SQLException {
        if (!java.util.Set.of("tlq_load", "tlq_query").contains(user)) throw new IllegalArgumentException();
        try (var statement = connection.prepareStatement("CREATE USER '" + user + "'@'%' IDENTIFIED BY ? REQUIRE SSL")) {
            statement.setString(1, password);
            statement.execute();
        }
    }

    private static Map<String, Object> result(String status, String stage, boolean partial) {
        return Map.of("status", status, "stage", stage, "ddlMayHaveCommitted", partial, "retryable", false);
    }
}
