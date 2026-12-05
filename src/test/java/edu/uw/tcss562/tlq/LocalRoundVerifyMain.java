package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.DriverManager;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Properties;
import java.util.stream.Collectors;

/** Manual read-only observer for one completed local round. No SQL writes or AWS calls. */
public final class LocalRoundVerifyMain {
    private static final ObjectMapper JSON = new ObjectMapper();

    public static void main(String[] args) {
        if (args.length != 4 || !args[2].matches("[A-Za-z0-9_]+") || !args[3].matches("[0-9]+")) {
            System.err.println("Usage: LocalRoundVerifyMain INPUT_CSV RUN_DIRECTORY LOCAL_DB_USER EXPECTED_ROWS");
            System.exit(2);
        }
        Path output = Path.of(args[1]).resolve("verification.json");
        Map<String, Object> report = new LinkedHashMap<>();
        report.put("status", "FAILED");
        report.put("scope", "LOCAL_REAL_MYSQL_FUNCTIONAL_VALIDATION_NOT_BENCHMARK");
        report.put("target", "127.0.0.1:3306/" + RoundDatabase.DATABASE);
        report.put("referenceMethod", "CSV-to-all-stored-fields comparison; fresh read-only execution of teammate SQL versus every HTTP result row");
        Properties properties = new Properties();
        int exit = 1;
        try {
            check(!Files.exists(output));
            report.put("stage", "VALIDATE_ARTIFACTS");
            Path csv = Path.of(args[0]).toRealPath();
            Path directory = Path.of(args[1]).toRealPath();
            long expectedCount = Long.parseLong(args[3]);
            JsonNode summary = JSON.readTree(directory.resolve("summary.json").toFile());
            JsonNode config = JSON.readTree(directory.resolve("run.json").toFile());
            check("PASSED".equals(summary.path("status").asText()) && config.path("roundMode").asBoolean());
            check("none".equals(config.path("auth").asText()));
            check(csv.equals(Path.of(config.path("csv").asText()).toRealPath()));
            check(summary.path("expectedRecords").asLong(-1) == expectedCount);
            check(summary.path("acknowledgedRecords").asLong(-1) == expectedCount);
            String run = summary.path("runId").asText();
            check(!run.isBlank() && run.equals(config.path("runId").asText()));
            int batchSize = config.path("batchSize").asInt();
            check(batchSize > 0);
            List<Map<String, String>> expected;
            try (var reader = Files.newBufferedReader(csv, StandardCharsets.UTF_8)) {
                expected = new CsvTransformer().transform(reader);
            }
            check(expected.size() == expectedCount);
            report.put("runId", run);
            report.put("expectedRows", expectedCount);
            report.put("inputSha256", HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256")
                .digest(Files.readAllBytes(csv))));
            report.put("stage", "SECURE_CONSOLE");
            var console = System.console();
            check(console != null);
            char[] password = console.readPassword("Local verification MySQL password (hidden; read-only): ");
            check(password != null && password.length > 0);
            try { properties.setProperty("password", new String(password)); }
            finally { Arrays.fill(password, '\0'); }
            properties.setProperty("user", args[2]);
            properties.setProperty("sslMode", "REQUIRED");
            properties.setProperty("autoReconnect", "false");
            properties.setProperty("connectTimeout", "5000");
            properties.setProperty("socketTimeout", "20000");
            JdbcLoadService.ConnectionFactory connections = () -> DriverManager.getConnection(
                "jdbc:mysql://127.0.0.1:3306/" + RoundDatabase.DATABASE, properties);
            report.put("stage", "VERIFY_DATABASE_AND_ALL_ROWS");
            try (var observer = connections.open()) {
                observer.setReadOnly(true);
                try (var statement = observer.createStatement();
                     var rows = statement.executeQuery("SELECT DATABASE(), CURRENT_USER(), VERSION()")) {
                    check(rows.next() && RoundDatabase.DATABASE.equals(rows.getString(1))
                        && (args[2] + "@127.0.0.1").equals(rows.getString(2)));
                    report.put("serverVersion", rows.getString(3));
                }
                String columns = PaymentSchema.JSON_FIELDS.stream().map(field -> "`" + field + "`").collect(Collectors.joining(","));
                try (var statement = observer.createStatement(); var rows = statement.executeQuery(
                        "SELECT run_id, source_object_key, " + columns + " FROM payments_raw ORDER BY id")) {
                    int index = 0;
                    while (rows.next()) {
                        check(index < expected.size() && run.equals(rows.getString(1)));
                        String source = csv.getFileName() + "#batch-%06d".formatted(index / batchSize + 1);
                        check(source.equals(rows.getString(2)));
                        for (int field = 0; field < 75; field++) {
                            check(Objects.equals(expected.get(index).get(PaymentSchema.JSON_FIELDS.get(field)), rows.getString(field + 3)));
                        }
                        index++;
                    }
                    check(index == expectedCount);
                    report.put("checkedRows", index);
                    report.put("all75FieldsAndProvenanceMatch", true);
                }
                try (var statement = observer.createStatement(); var rows = statement.executeQuery("SELECT COUNT(*) FROM loaded_destination_objects")) {
                    check(rows.next() && rows.getLong(1) == 0);
                    report.put("objectTrackerRows", 0);
                }
            }
            report.put("stage", "VERIFY_ALL_AGGREGATE_GROUPS");
            Map<String, Object> checks = new LinkedHashMap<>();
            var service = new RoundQueryService(connections);
            for (var group : RoundQueryService.Group.values()) {
                String label = group.name().toLowerCase(java.util.Locale.ROOT);
                JsonNode response = JSON.readTree(directory.resolve("responses/query-" + label + ".json").toFile());
                check(run.equals(response.path("runId").asText()));
                check("teammate-payment-aggregates-v1".equals(response.path("rulesVersion").asText()));
                var reference = service.query(group);
                compareAllGroups(group, reference, response.path("results"), expectedCount);
                checks.put(label, Map.of("status", "PASSED", "groupsChecked", reference.size(),
                    "totalRecordCount", expectedCount, "referenceResults", reference));
                System.out.println("PASSED " + label + ": all " + reference.size() + " groups; records=" + expectedCount);
            }
            report.put("queries", checks);
            report.put("stage", "COMPLETE");
            report.put("status", "PASSED");
            exit = 0;
        } catch (Exception failure) {
            report.put("error", "VERIFICATION_FAILED_NO_WRITES_OR_RETRIES");
            if (failure instanceof java.sql.SQLException sql) {
                report.put("databaseErrorCode", sql.getErrorCode());
                String state = sql.getSQLState();
                if (state != null && state.matches("[A-Z0-9]{5}")) report.put("sqlState", state);
            }
            System.err.println("Verification stopped; do not start the next workload. Inspect the safe report.");
        } finally { properties.clear(); }
        try {
            Files.writeString(output, JSON.writerWithDefaultPrettyPrinter().writeValueAsString(report),
                StandardCharsets.UTF_8, java.nio.file.StandardOpenOption.CREATE_NEW);
            System.out.println("Verification report: " + output.toAbsolutePath());
        } catch (Exception failure) {
            System.err.println("Verification report unavailable or already exists; previous evidence was not overwritten");
            exit = 1;
        }
        if (exit != 0) System.exit(exit);
    }

    static void compareAllGroups(RoundQueryService.Group group, List<Map<String, Object>> reference,
                                 JsonNode actual, long expectedRows) {
        check(actual.isArray() && actual.size() == reference.size());
        long count = 0;
        for (int index = 0; index < reference.size(); index++) {
            var row = reference.get(index);
            var result = actual.get(index);
            check(result.isObject() && result.size() == (group.column == null ? 2 : 3));
            check(result.path("record_count").isIntegralNumber());
            check(result.path("record_count").asLong() == ((Number) row.get("record_count")).longValue());
            check(result.path("total_amount").isTextual());
            check(new BigDecimal(result.path("total_amount").asText()).compareTo(new BigDecimal((String) row.get("total_amount"))) == 0);
            if (group.column != null) {
                JsonNode label = result.get(group.column);
                check(label != null && (row.get(group.column) == null ? label.isNull()
                    : label.isTextual() && row.get(group.column).equals(label.asText())));
            }
            count += ((Number) row.get("record_count")).longValue();
        }
        check(count == expectedRows);
    }

    private static void check(boolean condition) {
        if (!condition) throw new IllegalStateException("Local round verification mismatch");
    }
}
