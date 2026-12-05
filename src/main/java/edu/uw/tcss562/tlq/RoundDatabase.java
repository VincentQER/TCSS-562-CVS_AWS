package edu.uw.tcss562.tlq;

import java.nio.charset.StandardCharsets;
import java.sql.SQLException;
import java.util.List;

/** Destructive round preparation, restricted to two tables in the project database. */
public final class RoundDatabase {
    public static final String DATABASE = "tcss562_round_it";
    public static final String CLOUD_DATABASE = "tcss562_sync_v2";
    private final JdbcLoadService.ConnectionFactory connections;
    private final String database;

    public RoundDatabase(JdbcLoadService.ConnectionFactory connections) { this(connections, DATABASE); }

    private RoundDatabase(JdbcLoadService.ConnectionFactory connections, String database) {
        this.connections = connections; this.database = database;
    }

    static RoundDatabase cloud(JdbcLoadService.ConnectionFactory connections) {
        return new RoundDatabase(connections, CLOUD_DATABASE);
    }

    static RoundDatabase rds(JdbcLoadService.ConnectionFactory connections) {
        return new RoundDatabase(connections, RoundTarget.RDS_DATABASE);
    }

    static List<String> statements() throws java.io.IOException {
        try (var stream = RoundDatabase.class.getResourceAsStream("/aurora/payment_aggregates.sql")) {
            if (stream == null) throw new java.io.IOException("Round schema resource missing");
            String ddl = new String(stream.readAllBytes(), StandardCharsets.UTF_8)
                .replaceAll("(?m)^--.*$", "");
            var statements = java.util.Arrays.stream(ddl.split(";")).map(String::trim).filter(s -> !s.isEmpty()).toList();
            if (statements.size() != 5) throw new java.io.IOException("Expected two DDL and three aggregate statements");
            return statements;
        }
    }

    /** DDL may partially commit. Never retry or attempt rollback-based recovery. */
    public void prepare() throws Exception {
        var creates = statements().subList(0, 2);
        try (var connection = connections.open()) {
            if (!database.equals(connection.getCatalog())) throw new SQLException("Project database mismatch");
            try (var statement = connection.createStatement();
                 var result = statement.executeQuery("SELECT @@default_storage_engine")) {
                if (!result.next() || !"InnoDB".equalsIgnoreCase(result.getString(1))) {
                    throw new SQLException("Round DDL requires the InnoDB default engine");
                }
            }
            try (var statement = connection.createStatement()) {
                for (String table : List.of("payments_raw", "loaded_destination_objects")) {
                    statement.executeUpdate("DROP TABLE IF EXISTS `" + database + "`.`" + table + "`");
                    // MySQL reports the expected missing-table IF EXISTS note as warning 1051.
                    for (var warning = statement.getWarnings(); warning != null; warning = warning.getNextWarning()) {
                        if (warning.getErrorCode() != 1051) throw new SQLException("Preparation warning");
                    }
                    statement.clearWarnings();
                }
                for (String ddl : creates) {
                    statement.executeUpdate(ddl.replace("CREATE TABLE IF NOT EXISTS ",
                        "CREATE TABLE IF NOT EXISTS `" + database + "`."));
                    if (statement.getWarnings() != null) throw new SQLException("Preparation warning");
                }
                if (connection.getWarnings() != null) throw new SQLException("Preparation warning");
            }
        }
    }
}
