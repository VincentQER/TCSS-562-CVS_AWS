package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.DriverManager;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Properties;

/** Interactive local-only preparation. Never reads environment credentials or calls AWS. */
public final class LocalRoundPrepareMain {
    public static void main(String[] args) {
        if (args.length != 2 || !args[1].matches("[A-Za-z0-9_]+")) {
            System.err.println("Usage: LocalRoundPrepareMain NEW_REPORT_FILE LOCAL_DB_USER");
            System.exit(2);
        }
        Map<String, Object> report = new LinkedHashMap<>();
        report.put("status", "FAILED");
        report.put("target", "127.0.0.1:3306/tcss562_round_it");
        Properties properties = new Properties();
        int exit = 1;
        try {
            if (!"1".equals(System.getenv("TLQ_ROUND_ENTRY"))) throw new IllegalStateException("Use the locked Bash round entry");
            if (Files.exists(Path.of(args[0]))) throw new IllegalStateException("Refuse report overwrite");
            var console = System.console();
            if (console == null) throw new IllegalStateException("Secure console required");
            char[] password = console.readPassword("Local MySQL password (hidden; rebuilds two tcss562_round_it tables): ");
            if (password == null || password.length == 0) throw new IllegalStateException("Password cancelled");
            try { properties.setProperty("password", new String(password)); }
            finally { Arrays.fill(password, '\0'); }
            properties.setProperty("user", args[1]);
            properties.setProperty("sslMode", "REQUIRED");
            properties.setProperty("autoReconnect", "false");
            properties.setProperty("connectTimeout", "5000");
            properties.setProperty("socketTimeout", "20000");
            JdbcLoadService.ConnectionFactory connections = () -> DriverManager.getConnection(
                "jdbc:mysql://127.0.0.1:3306/tcss562_round_it", properties);
            report.put("stage", "LOCAL_IDENTITY_PREFLIGHT");
            try (var connection = connections.open(); var statement = connection.createStatement();
                 var rows = statement.executeQuery("SELECT DATABASE(), CURRENT_USER(), VERSION(), @@collation_database, @@sql_mode")) {
                if (!rows.next() || !RoundDatabase.DATABASE.equals(rows.getString(1))
                        || !(args[1] + "@127.0.0.1").equals(rows.getString(2))) {
                    throw new IllegalStateException("Local database identity mismatch");
                }
                report.put("serverVersion", rows.getString(3));
                report.put("databaseCollation", rows.getString(4));
                report.put("sqlMode", rows.getString(5));
            }
            report.put("stage", "DROP_AND_CREATE");
            long started = System.nanoTime();
            try { new RoundDatabase(connections).prepare(); }
            finally { report.put("ddlElapsedMs", (System.nanoTime() - started) / 1_000_000.0); }
            report.put("status", "PASSED");
            report.put("stage", "COMPLETE");
            exit = 0;
        } catch (Exception failure) {
            report.put("error", "PREPARATION_STOPPED_NO_RETRY_POSSIBLE_PARTIAL_DDL");
            if (failure instanceof java.sql.SQLException sql) {
                report.put("databaseErrorCode", sql.getErrorCode());
                String state = sql.getSQLState();
                if (state != null && state.matches("[A-Z0-9]{5}")) report.put("sqlState", state);
            }
            System.err.println("Local preparation stopped; no automatic retry; inspect the safe report");
        } finally { properties.clear(); }
        try {
            // CREATE_NEW preserves any previous report even on failure paths.
            Files.writeString(Path.of(args[0]), new ObjectMapper().writerWithDefaultPrettyPrinter().writeValueAsString(report),
                java.nio.charset.StandardCharsets.UTF_8, java.nio.file.StandardOpenOption.CREATE_NEW);
        } catch (Exception failure) {
            System.err.println("Preparation report unavailable; stop and reconcile before another round");
            exit = 1;
        }
        System.exit(exit);
    }
}
