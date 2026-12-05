package edu.uw.tcss562.tlq;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.SQLException;
import java.util.Map;
import java.util.Properties;

/** Single-host MySQL connection; credentials never appear in URL, output or toString(). */
public final class MysqlConnectionFactory implements JdbcLoadService.ConnectionFactory {
    private boolean rdsProfile;
    private String roundRole;
    private final String url;
    private final Properties properties;
    private final String table;
    private final SecretCredentials secrets;
    @FunctionalInterface interface Connector { Connection connect(String url, Properties properties) throws SQLException; }
    private final Connector connector;

    private MysqlConnectionFactory(String url, Properties properties, String table, SecretCredentials secrets, Connector connector) {
        this.url = url;
        this.properties = properties;
        this.table = table;
        this.secrets = secrets;
        this.connector = connector;
    }

    static MysqlConnectionFactory fromEnvironment(Map<String, String> environment) {
        return fromEnvironment(environment, SecretCredentials::readAws, System::nanoTime, DriverManager::getConnection);
    }

    static java.util.function.Supplier<MysqlConnectionFactory> environmentSupplier() {
        return new java.util.function.Supplier<>() {
            private MysqlConnectionFactory factory;
            @Override public synchronized MysqlConnectionFactory get() {
                if (factory == null) factory = fromEnvironment(System.getenv());
                return factory;
            }
        };
    }

    static MysqlConnectionFactory fromEnvironment(Map<String, String> environment, SecretCredentials.Reader reader,
            java.util.function.LongSupplier clock, Connector connector) {
        boolean rds = RoundTarget.rds(environment);
        String role = environment.get("TLQ_DB_ROLE");
        if (rds) RoundTarget.validate(environment, role);
        String host = required(environment, "DB_HOST");
        String database = required(environment, "DB_NAME");
        String table = required(environment, "DB_TABLE");
        if (!host.matches("[A-Za-z0-9.-]+") || !database.matches("[A-Za-z0-9_]+")
                || !table.matches("[A-Za-z_][A-Za-z0-9_]{0,63}")) {
            throw new IllegalStateException("Invalid database host, database or table configuration");
        }
        int port;
        try { port = Integer.parseInt(environment.getOrDefault("DB_PORT", "3306")); }
        catch (NumberFormatException exception) { throw new IllegalStateException("Invalid DB_PORT"); }
        if (port < 1 || port > 65535) throw new IllegalStateException("Invalid DB_PORT");
        String sslMode = environment.getOrDefault("DB_SSL_MODE", "VERIFY_IDENTITY");
        if (!java.util.Set.of("VERIFY_IDENTITY", "VERIFY_CA", "REQUIRED", "DISABLED").contains(sslMode)) {
            throw new IllegalStateException("Invalid DB_SSL_MODE");
        }
        Properties properties = new Properties();
        SecretCredentials secrets = null;
        if (environment.containsKey("DB_SECRET_ARN")) {
            if (environment.containsKey("DB_USER") || environment.containsKey("DB_PASSWORD")) {
                throw new IllegalStateException("Conflicting database credential modes");
            }
            String arn = required(environment, "DB_SECRET_ARN");
            if (!arn.matches("arn:aws[a-z-]*:secretsmanager:[a-z0-9-]+:[0-9]{12}:secret:[A-Za-z0-9/_+=.@-]+")) {
                throw new IllegalStateException("Invalid DB_SECRET_ARN");
            }
            String arnRegion = arn.split(":")[3];
            String region = environment.getOrDefault("DB_SECRET_REGION", arnRegion);
            if (!region.equals(arnRegion)) throw new IllegalStateException("Secret region mismatch");
            int ttl;
            try { ttl = Integer.parseInt(environment.getOrDefault("DB_SECRET_CACHE_SECONDS", "300")); }
            catch (NumberFormatException exception) { throw new IllegalStateException("Invalid secret cache TTL"); }
            if (ttl < 0 || ttl > 3600) throw new IllegalStateException("Invalid secret cache TTL");
            secrets = new SecretCredentials(arn, region, ttl, reader, clock);
        } else {
            properties.setProperty("user", required(environment, "DB_USER"));
            properties.setProperty("password", required(environment, "DB_PASSWORD"));
        }
        properties.setProperty("sslMode", sslMode);
        properties.setProperty("autoReconnect", "false");
        properties.setProperty("autoReconnectForPools", "false");
        properties.setProperty("continueBatchOnError", "false");
        properties.setProperty("rewriteBatchedStatements", "false");
        properties.setProperty("useServerPrepStmts", "true");
        properties.setProperty("jdbcCompliantTruncation", "true");
        properties.setProperty("connectTimeout", "5000");
        properties.setProperty("socketTimeout", "20000");
        properties.setProperty("characterEncoding", "UTF-8");
        var factory = new MysqlConnectionFactory("jdbc:mysql://" + host + ":" + port + "/" + database, properties, table, secrets, connector);
        factory.rdsProfile = rds;
        factory.roundRole = role;
        return factory;
    }

    private static String required(Map<String, String> environment, String name) {
        String value = environment.get(name);
        if (value == null || value.isEmpty()) throw new IllegalStateException("Missing " + name);
        return value;
    }

    String table() { return table; }
    boolean isProjectRoundTarget() { return url.endsWith("/" + (rdsProfile ? RoundTarget.RDS_DATABASE : RoundDatabase.CLOUD_DATABASE)) && "payments_raw".equals(table); }

    void requireRoundRole(String role) {
        if (rdsProfile && !role.equals(roundRole)) throw new IllegalStateException("RDS handler role mismatch");
    }

    private void verifyRdsConnection(Connection connection) throws SQLException {
        if (!rdsProfile) return;
        if (!RoundTarget.RDS_DATABASE.equals(connection.getCatalog())) throw new SQLException("RDS catalog mismatch");
        try (var statement = connection.createStatement(); var rows = statement.executeQuery("SELECT CURRENT_USER(), VERSION(), @@SESSION.sql_mode")) {
            if (!rows.next() || !(RoundTarget.username(roundRole) + "@%").equals(rows.getString(1))
                    || !rows.getString(2).matches("8\\.4\\.11(?:-[A-Za-z0-9._-]+)?")) {
                throw new SQLException("RDS effective account or engine version mismatch");
            }
            for (String mode : rows.getString(3).split(",")) {
                if ("NO_BACKSLASH_ESCAPES".equalsIgnoreCase(mode.trim())) throw new SQLException("RDS SQL mode conflicts with canonical SQL");
            }
        }
    }

    /** Dedicated preparation account; deliberately skips checks for tables that may not exist yet. */
    Connection openForRoundPreparation() throws SQLException {
        requireRoundRole("prepare");
        if (!isProjectRoundTarget() || secrets == null || !"VERIFY_IDENTITY".equals(properties.getProperty("sslMode"))) {
            throw new SQLException("Preparation configuration rejected");
        }
        Connection connection = null;
        Properties connectionProperties = new Properties();
        try {
            var credentials = secrets.get();
            if (!(rdsProfile ? RoundTarget.username("prepare") : "tlq_prepare_v2").equals(credentials.username)) throw new IllegalStateException();
            connectionProperties.putAll(properties);
            connectionProperties.setProperty("user", credentials.username);
            connectionProperties.setProperty("password", credentials.password);
            connection = connector.connect(url, connectionProperties);
            if (rdsProfile) { verifyRdsConnection(connection); return connection; }
            if (!RoundDatabase.CLOUD_DATABASE.equals(connection.getCatalog())) throw new SQLException();
            try (var statement = connection.createStatement(); var rows = statement.executeQuery("SELECT CURRENT_USER()")) {
                if (!rows.next() || !"tlq_prepare_v2@%".equals(rows.getString(1))) throw new SQLException();
            }
            return connection;
        } catch (SQLException | RuntimeException failure) {
            secrets.invalidate();
            if (connection != null) try { connection.close(); } catch (SQLException ignored) { }
            throw new SQLException("Preparation connection unavailable");
        } finally { connectionProperties.clear(); }
    }

    @Override public Connection open() throws SQLException {
        Connection connection = null;
        try {
            Properties connectionProperties = new Properties();
            connectionProperties.putAll(properties);
            if (secrets != null) {
                var credentials = secrets.get();
                if (rdsProfile && !RoundTarget.username(roundRole).equals(credentials.username)) throw new IllegalStateException("RDS Secret account mismatch");
                connectionProperties.setProperty("user", credentials.username);
                connectionProperties.setProperty("password", credentials.password);
            }
            try { connection = connector.connect(url, connectionProperties); }
            finally { connectionProperties.clear(); }
            verifyRdsConnection(connection);
            // Reject typed schemas until date/amount conversions have been agreed.
            java.util.Set<String> textColumns = new java.util.HashSet<>();
            try (var columns = connection.getMetaData().getColumns(connection.getCatalog(), null, table, null)) {
                while (columns.next()) {
                    // JDBC table-name patterns may treat underscores as wildcards.
                    if (!table.equals(columns.getString("TABLE_NAME"))) continue;
                    int type = columns.getInt("DATA_TYPE");
                    if (java.util.Set.of(java.sql.Types.CHAR, java.sql.Types.VARCHAR, java.sql.Types.LONGVARCHAR,
                            java.sql.Types.NCHAR, java.sql.Types.NVARCHAR, java.sql.Types.LONGNVARCHAR).contains(type)) {
                        textColumns.add(columns.getString("COLUMN_NAME"));
                    }
                }
            }
            if (!textColumns.contains("run_id") || !textColumns.containsAll(PaymentSchema.JSON_FIELDS)) {
                throw new SQLException("Load requires run_id and all 75 fields to use textual columns");
            }
            try (var statement = connection.prepareStatement(
                    "SELECT ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = ?")) {
                statement.setString(1, table);
                try (var result = statement.executeQuery()) {
                    if (!result.next() || !"InnoDB".equalsIgnoreCase(result.getString(1))) {
                        throw new SQLException("Load requires an InnoDB transactional table");
                    }
                }
            }
            return connection;
        } catch (SQLException | RuntimeException exception) {
            if (secrets != null) secrets.invalidate();
            if (connection != null) try { connection.close(); } catch (SQLException | RuntimeException ignored) { }
            String state = exception instanceof SQLException sql ? sql.getSQLState() : null;
            if (state != null && !state.matches("[A-Z0-9]{5}")) state = null;
            int code = exception instanceof SQLException sql ? sql.getErrorCode() : 0;
            throw new SQLException("Database connection unavailable", state, code);
        }
    }
}
