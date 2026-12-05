package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.sql.Connection;
import java.sql.DriverManager;
import java.util.Arrays;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.stream.Collectors;

/** Independent local MySQL reference for completed cloud rounds; never invokes AWS or writes persistent tables. */
public final class CloudRoundReferenceMain {
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final String COLLATION = "utf8mb4_0900_ai_ci";
    private static final String SOURCE_HASH = "c331ae9768ca713327fc51feb06e2240a806c953beac182399b34e7b5e8d1fb5";
    private static final String WEIGHT_SQL = "SELECT HEX(WEIGHT_STRING(CAST(? AS CHAR CHARACTER SET utf8mb4) COLLATE utf8mb4_0900_ai_ci))";

    public static void main(String[] args) {
        boolean framedInput = (args.length == 2 && "check-stdin".equals(args[0]))
            || (args.length == 4 && "verify-stdin".equals(args[0]));
        boolean checkOnly = args.length == 2 && ("check".equals(args[0]) || "check-stdin".equals(args[0]));
        boolean verify = args.length == 4 && ("verify".equals(args[0]) || "verify-stdin".equals(args[0]));
        if ((!checkOnly && !verify) || !args[args.length - 1].matches("[A-Za-z0-9_]+")) {
            System.err.println("Usage: CloudRoundReferenceMain check|check-stdin LOCAL_USER | verify|verify-stdin INPUT_CSV RUN_DIRECTORY LOCAL_USER");
            System.exit(2);
        }
        String user = args[args.length - 1];
        Properties properties = new Properties();
        Map<String, Object> report = new LinkedHashMap<>();
        report.put("status", "FAILED");
        report.put("scope", "OHIO_100K_FUNCTIONAL_VALIDATION_NOT_BENCHMARK");
        report.put("referenceTarget", "127.0.0.1:3306/" + RoundDatabase.DATABASE);
        report.put("referenceMethod", "Source CSV in a connection-local temporary teammate table; original SQL; MySQL collation weights for complete group matching");
        Path output = checkOnly ? Path.of("test-output/ohio-v2-100k-reference-ready-20261113")
            .resolve("precheck-" + java.util.UUID.randomUUID() + ".json") : null;
        int exit = 1;
        try {
            JsonNode summary = null;
            JsonNode config = null;
            Path csv = null;
            Path directory = null;
            if (verify) {
                csv = Path.of(args[1]).toRealPath();
                directory = Path.of(args[2]).toRealPath();
                output = directory.resolve("reference-verification.json");
                require(!Files.exists(output));
                summary = JSON.readTree(directory.resolve("summary.json").toFile());
                config = JSON.readTree(directory.resolve("run.json").toFile());
                require("PASSED".equals(summary.path("status").asText()) && config.path("cloudRoundMode").asBoolean());
                require("tcss562-dev".equals(config.path("profile").asText()) && config.path("batchSize").asInt() == 200);
                require(summary.path("acknowledgedRecords").asLong() == 99998 && summary.path("successfulLoadBatches").asInt() == 500);
                require(csv.equals(Path.of(config.path("csv").asText()).toRealPath()));
                require(summary.path("runId").asText().equals(config.path("runId").asText()));
                var remoteSteps = new java.util.ArrayList<String>();
                for (var step : summary.path("steps")) {
                    String stage = step.path("stage").asText();
                    if (List.of("prepare-round", "transform", "load", "query").contains(stage)) {
                        require("PASSED".equals(step.path("status").asText()) && step.path("httpStatus").asInt() == 200);
                        remoteSteps.add(stage);
                    }
                }
                var expectedSteps = new java.util.ArrayList<String>();
                expectedSteps.add("prepare-round");
                for (int i = 0; i < 500; i++) expectedSteps.addAll(List.of("transform", "load"));
                expectedSteps.addAll(List.of("query", "query", "query"));
                require(remoteSteps.equals(expectedSteps));
                String sha = HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(csv)));
                require(SOURCE_HASH.equals(sha));
                report.put("inputSha256", sha);
                report.put("runId", summary.path("runId").asText());
                for (String key : List.of("preparationElapsedMs", "preparationRequestElapsedMs", "tlqElapsedMs", "totalElapsedMs", "timingScope")) {
                    report.put(key, summary.get(key));
                }
            }
            report.put("stage", "SECURE_CONSOLE");
            var console = System.console();
            require(framedInput || console != null);
            report.put("passwordInput", framedInput ? "POWERSHELL_SECURESTRING_LENGTH_FRAMED_UTF8_PIPE" : "JAVA_CONSOLE");
            if (console != null) report.put("consoleCharset", console.charset().name());
            report.put("stage", "READ_HIDDEN_PASSWORD");
            char[] password = framedInput ? readFramedPassword(System.in)
                : console.readPassword("Existing local MySQL test account password (hidden): ");
            require(password != null && password.length > 0);
            try { properties.setProperty("password", new String(password)); }
            finally { Arrays.fill(password, '\0'); }
            properties.setProperty("user", user);
            properties.setProperty("sslMode", "REQUIRED");
            properties.setProperty("autoReconnect", "false");
            properties.setProperty("connectTimeout", "5000");
            properties.setProperty("socketTimeout", "20000");
            properties.setProperty("characterEncoding", "UTF-8");
            properties.setProperty("connectionCollation", COLLATION);
            properties.setProperty("useServerPrepStmts", "true");
            properties.setProperty("rewriteBatchedStatements", "false");
            report.put("configuredTarget", Map.of("host", "127.0.0.1", "port", 3306,
                "database", RoundDatabase.DATABASE, "username", user, "tls", "REQUIRED", "autoReconnect", false));
            report.put("stage", "CONNECT_LOCAL_REFERENCE");
            try (var connection = DriverManager.getConnection("jdbc:mysql://127.0.0.1:3306/" + RoundDatabase.DATABASE, properties)) {
                report.put("stage", "CHECK_REFERENCE_PROPERTIES");
                try (var statement = connection.createStatement(); var rows = statement.executeQuery("SHOW SESSION STATUS LIKE 'Ssl_cipher'")) {
                    require(rows.next() && rows.getString(2) != null && !rows.getString(2).isEmpty());
                    report.put("negotiatedTlsCipher", rows.getString(2));
                }
                try (var statement = connection.createStatement(); var rows = statement.executeQuery(
                        "SELECT DATABASE(), CURRENT_USER(), VERSION(), @@collation_database, @@default_storage_engine, @@sql_mode")) {
                    require(rows.next());
                    report.put("observedProperties", Map.of("database", rows.getString(1), "currentUser", rows.getString(2),
                        "version", rows.getString(3), "collation", rows.getString(4), "storageEngine", rows.getString(5),
                        "noBackslashEscapes", Arrays.asList(rows.getString(6).split(",")).contains("NO_BACKSLASH_ESCAPES")));
                    require(RoundDatabase.DATABASE.equals(rows.getString(1))
                        && (user + "@127.0.0.1").equals(rows.getString(2)) && rows.getString(3).startsWith("8.4.")
                        && COLLATION.equals(rows.getString(4)) && "InnoDB".equalsIgnoreCase(rows.getString(5))
                        && !Arrays.asList(rows.getString(6).split(",")).contains("NO_BACKSLASH_ESCAPES"));
                    report.put("referenceServerVersion", rows.getString(3));
                    report.put("collation", rows.getString(4));
                }
                report.put("stage", "CREATE_SESSION_TEMPORARY_TABLE");
                try (var statement = connection.createStatement()) {
                    // This fresh connection creates a temporary shadow; persistent payments_raw is never changed.
                    statement.execute(temporaryDdl());
                    require(statement.getWarnings() == null && connection.getWarnings() == null);
                }
                if (checkOnly) {
                    System.out.println("PASSED local reference identity, collation and temporary-table permission; no persistent writes");
                    return;
                }
                report.put("stage", "LOAD_CSV_REFERENCE_ONLY");
                List<Map<String, String>> records;
                try (var reader = Files.newBufferedReader(csv)) { records = new CsvTransformer().transform(reader); }
                require(records.size() == 99998);
                loadTemporary(connection, records);
                report.put("referenceRows", records.size());
                report.put("stage", "COMPARE_ALL_HTTP_GROUPS");
                Map<String, Object> checks = new LinkedHashMap<>();
                for (var group : RoundQueryService.Group.values()) {
                    String name = group.name().toLowerCase(java.util.Locale.ROOT);
                    Map<String, Map<String, Object>> expected = new LinkedHashMap<>();
                    try (var statement = connection.createStatement(); var rows = statement.executeQuery(RoundQueryService.sql(group))) {
                        while (rows.next()) {
                            Map<String, Object> row = new LinkedHashMap<>();
                            String label = group.column == null ? "" : rows.getString(group.column);
                            if (group.column != null) row.put(group.column, label);
                            row.put("record_count", rows.getLong("record_count"));
                            row.put("total_amount", rows.getBigDecimal("total_amount").toPlainString());
                            require(expected.put(weight(connection, label), row) == null);
                        }
                    }
                    JsonNode response = JSON.readTree(directory.resolve("responses/query-" + name + ".json").toFile());
                    require(summary.path("runId").asText().equals(response.path("runId").asText())
                        && "teammate-payment-aggregates-v1".equals(response.path("rulesVersion").asText()));
                    compare(connection, group, expected, response.path("results"));
                    int expectedGroups = switch (group) { case OVERALL -> 1; case STATE -> 56; case HOSPITAL -> 136; };
                    require(expected.size() == expectedGroups);
                    checks.put(name, Map.of("status", "PASSED", "groupsChecked", expected.size(),
                        "referenceResults", expected.values(), "actualResults", response.path("results")));
                    System.out.println("PASSED " + name + ": " + expected.size() + " groups; SQL collation equivalence");
                }
                report.put("queries", checks);
                report.put("persistentWrites", false);
                report.put("awsCalls", 0);
                report.put("stage", "COMPLETE");
                report.put("status", "PASSED");
                exit = 0;
            }
        } catch (Exception failure) {
            report.put("error", "REFERENCE_VERIFICATION_FAILED_NO_AUTOMATIC_RETRY");
            report.putAll(safeFailure(failure, String.valueOf(report.get("stage"))));
            try { System.err.println(JSON.writeValueAsString(report)); }
            catch (Exception ignored) { System.err.println("Safe diagnostic serialization unavailable"); }
            System.err.println("Reference verification stopped; no cloud invocation or persistent-table write was performed");
        } finally { properties.clear(); }
        if (output != null) {
            try {
                Files.writeString(output, JSON.writerWithDefaultPrettyPrinter().writeValueAsString(report), StandardOpenOption.CREATE_NEW);
                System.out.println("Reference report: " + output);
            } catch (Exception failure) { System.err.println("Reference report already exists or is unavailable"); exit = 1; }
        }
        if (exit != 0) System.exit(exit);
    }

    /** Preserve all characters, including surrounding whitespace, CR/LF and Unicode; never trim or log input. */
    static char[] readFramedPassword(java.io.InputStream input) throws Exception {
        var stream = new java.io.DataInputStream(input);
        int size = stream.readInt();
        require(size > 0 && size <= 1024 * 1024);
        byte[] bytes = new byte[size];
        java.nio.CharBuffer decoded = null;
        try {
            stream.readFully(bytes);
            decoded = java.nio.charset.StandardCharsets.UTF_8.newDecoder()
                .onMalformedInput(java.nio.charset.CodingErrorAction.REPORT)
                .onUnmappableCharacter(java.nio.charset.CodingErrorAction.REPORT)
                .decode(java.nio.ByteBuffer.wrap(bytes));
            char[] result = new char[decoded.remaining()];
            decoded.get(result);
            return result;
        } finally {
            Arrays.fill(bytes, (byte) 0);
            if (decoded != null && decoded.hasArray()) Arrays.fill(decoded.array(), '\0');
        }
    }

    /** Return only structured classification; never include raw exception messages, URLs, SQL or credentials. */
    static Map<String, Object> safeFailure(Throwable failure, String stage) {
        java.sql.SQLException sql = null;
        boolean tls = false;
        Throwable current = failure;
        for (int i = 0; current != null && i < 12; i++, current = current.getCause()) {
            if (sql == null && current instanceof java.sql.SQLException candidate) sql = candidate;
            if (current instanceof javax.net.ssl.SSLException) tls = true;
        }
        int code = sql == null ? 0 : sql.getErrorCode();
        String state = sql == null ? null : sql.getSQLState();
        String category;
        if (tls) category = "TLS_HANDSHAKE_FAILURE";
        else if (code == 1045 || "28000".equals(state)) category = "AUTHENTICATION_REJECTED";
        else if (code == 1044) category = "DATABASE_ACCESS_DENIED";
        else if (code == 1049) category = "REFERENCE_DATABASE_NOT_FOUND";
        else if (code == 1130) category = "CLIENT_HOST_NOT_ALLOWED";
        else if ((code == 1142 || code == 1227) && "CREATE_SESSION_TEMPORARY_TABLE".equals(stage)) category = "TEMPORARY_TABLE_PRIVILEGE_DENIED";
        else if (code == 1142 || code == 1227) category = "DATABASE_PRIVILEGE_DENIED";
        else if (state != null && state.startsWith("08")) category = "DATABASE_CONNECTION_FAILURE";
        else if ("SECURE_CONSOLE".equals(stage)) category = "INTERACTIVE_CONSOLE_UNAVAILABLE";
        else if ("READ_HIDDEN_PASSWORD".equals(stage)) category = "HIDDEN_PASSWORD_INPUT_UNAVAILABLE";
        else if ("CHECK_REFERENCE_PROPERTIES".equals(stage) && sql == null) category = "REFERENCE_PROPERTIES_MISMATCH";
        else category = sql == null ? "LOCAL_REFERENCE_CHECK_FAILURE" : "DATABASE_OPERATION_FAILURE";
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("errorCategory", category);
        result.put("exceptionType", failure.getClass().getSimpleName());
        result.put("databaseErrorCode", code);
        result.put("sqlState", state != null && state.matches("[A-Z0-9]{5}") ? state : null);
        return result;
    }

    static String temporaryDdl() throws Exception {
        return RoundDatabase.statements().get(1).replace("CREATE TABLE IF NOT EXISTS payments_raw",
            "CREATE TEMPORARY TABLE payments_raw");
    }

    private static void loadTemporary(Connection connection, List<Map<String, String>> records) throws Exception {
        String columns = PaymentSchema.JSON_FIELDS.stream().map(field -> "`" + field + "`").collect(Collectors.joining(","));
        String sql = "INSERT INTO payments_raw (run_id, source_object_key," + columns + ") VALUES ("
            + String.join(",", java.util.Collections.nCopies(77, "?")) + ")";
        connection.setAutoCommit(false);
        try (var statement = connection.prepareStatement(sql)) {
            for (int i = 0; i < records.size(); i++) {
                statement.setString(1, "independent-csv-reference");
                statement.setString(2, "100K_RECORDS.csv#reference");
                for (int j = 0; j < 75; j++) statement.setString(j + 3, records.get(i).get(PaymentSchema.JSON_FIELDS.get(j)));
                statement.addBatch();
                if ((i + 1) % 200 == 0 || i + 1 == records.size()) {
                    int[] counts = statement.executeBatch();
                    for (int count : counts) require(count == 1 || count == java.sql.Statement.SUCCESS_NO_INFO);
                    require(statement.getWarnings() == null && connection.getWarnings() == null);
                    connection.commit();
                    statement.clearBatch();
                }
            }
        }
        connection.setAutoCommit(true);
    }

    static String weight(Connection connection, String label) throws Exception {
        if (label == null) return "NULL";
        try (var statement = connection.prepareStatement(WEIGHT_SQL)) {
            statement.setString(1, label);
            try (var rows = statement.executeQuery()) { require(rows.next()); return "TEXT:" + rows.getString(1); }
        }
    }

    static void compare(Connection connection, RoundQueryService.Group group,
                        Map<String, Map<String, Object>> expected, JsonNode actual) throws Exception {
        require(actual.isArray() && actual.size() == expected.size());
        var remaining = new LinkedHashMap<>(expected);
        long count = 0;
        for (var row : actual) {
            require(row.isObject() && row.size() == (group.column == null ? 2 : 3));
            String label = "";
            if (group.column != null) {
                var node = row.get(group.column);
                require(node != null && (node.isNull() || node.isTextual()));
                label = node.isNull() ? null : node.asText();
            }
            var reference = remaining.remove(weight(connection, label));
            require(reference != null && row.path("record_count").isIntegralNumber() && row.path("total_amount").isTextual());
            require(row.path("record_count").asLong() == ((Number) reference.get("record_count")).longValue());
            require(new BigDecimal(row.path("total_amount").asText()).compareTo(new BigDecimal((String) reference.get("total_amount"))) == 0);
            count += row.path("record_count").asLong();
        }
        require(remaining.isEmpty() && count == 99998);
    }

    private static void require(boolean condition) {
        if (!condition) throw new IllegalStateException("Independent SQL reference mismatch or unsupported reference target");
    }
}
