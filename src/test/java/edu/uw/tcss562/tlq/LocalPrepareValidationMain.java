package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.DriverManager;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Properties;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import java.util.stream.Collectors;

/** One password, real Prepare/Load/Query handlers over loopback, two rounds and a JDBC failure case. */
public final class LocalPrepareValidationMain {
    private static final ObjectMapper JSON = new ObjectMapper();
    private static final String USER = "tlq_load_it";

    public static void main(String[] args) {
        Path directory = Path.of("test-output", "local-prepare-real-" + UUID.randomUUID()).toAbsolutePath();
        Map<String, Object> report = new LinkedHashMap<>();
        report.put("status", "FAILED");
        report.put("scope", "LOCAL_REAL_PREPARE_HANDLER_AND_MYSQL_FUNCTIONAL_ONLY_NOT_BENCHMARK");
        report.put("target", "127.0.0.1:3306/tcss562_round_it");
        report.put("credentialBoundary", "One hidden local password; injected localhost JDBC only; AWS secret/IAM path not exercised");
        String stage = "INPUT_PREFLIGHT";
        Properties properties = new Properties();
        AtomicReference<String> activeRun = new AtomicReference<>();
        AtomicBoolean failPreparation = new AtomicBoolean();
        List<Map<String, Object>> preparations = new ArrayList<>();
        try {
            require(args.length == 0, "No arguments or password parameters allowed");
            require(!Files.exists(Path.of(".local-round.lock")), "Existing round lock requires reconciliation");
            List<Path> inputs = List.of(input("1K_RECORDS.csv"), input("10K_RECORDS.csv"));
            require(Files.isRegularFile(Path.of("target/client-sync-tlq.jar")), "Build the updated JAR first");
            Files.createDirectories(directory);
            report.put("prepareHandlerClass", RoundPrepareUrlHandler.class.getName());
            report.put("jarSha256", sha256(Path.of("target/client-sync-tlq.jar")));
            List<List<Map<String, String>>> sourceRows = new ArrayList<>();
            for (int index = 0; index < inputs.size(); index++) {
                try (var reader = Files.newBufferedReader(inputs.get(index), StandardCharsets.UTF_8)) {
                    var rows = new CsvTransformer().transform(reader);
                    require(rows.size() == (index == 0 ? 998 : 9998), "Unexpected input size");
                    for (var group : RoundQueryService.Group.values()) CsvAggregateReference.aggregate(rows, group);
                    sourceRows.add(rows);
                }
            }
            stage = "SECURE_CONSOLE";
            var console = System.console(); require(console != null, "Secure foreground console required");
            char[] password = console.readPassword("Local MySQL tlq_load_it password (hidden; tcss562_round_it ONLY): ");
            require(password != null && password.length > 0, "Password cancelled");
            try { properties.setProperty("password", new String(password)); }
            finally { Arrays.fill(password, '\0'); }
            properties.setProperty("user", USER);
            properties.setProperty("sslMode", "REQUIRED");
            properties.setProperty("autoReconnect", "false");
            properties.setProperty("autoReconnectForPools", "false");
            properties.setProperty("continueBatchOnError", "false");
            properties.setProperty("rewriteBatchedStatements", "false");
            properties.setProperty("useServerPrepStmts", "true");
            properties.setProperty("jdbcCompliantTruncation", "true");
            properties.setProperty("connectTimeout", "5000");
            properties.setProperty("socketTimeout", "20000");
            properties.setProperty("characterEncoding", "UTF-8");
            JdbcLoadService.ConnectionFactory connections = () -> {
                var connection = DriverManager.getConnection("jdbc:mysql://127.0.0.1:3306/tcss562_round_it", properties);
                try {
                    require(RoundDatabase.DATABASE.equals(connection.getCatalog()), "Local database mismatch");
                    return connection;
                } catch (Exception failure) { connection.close(); throw new java.sql.SQLException("Local database mismatch"); }
            };
            stage = "LOCAL_DATABASE_IDENTITY";
            try (var connection = connections.open(); var statement = connection.createStatement();
                 var rows = statement.executeQuery("SELECT DATABASE(), CURRENT_USER(), VERSION(), @@collation_database")) {
                require(rows.next() && RoundDatabase.DATABASE.equals(rows.getString(1))
                    && (USER + "@127.0.0.1").equals(rows.getString(2)), "Local database identity mismatch");
                report.put("serverVersion", rows.getString(3)); report.put("databaseCollation", rows.getString(4));
            }
            var loader = new JdbcLoadService(connections, "payments_raw", true);
            var query = new RoundQueryService(connections);
            var prepare = RoundPrepareUrlHandler.localValidation(() -> {
                Map<String, Object> item = new LinkedHashMap<>();
                item.put("runId", activeRun.get());
                item.put("controlledFailure", failPreparation.get());
                preparations.add(item);
                if (failPreparation.get()) {
                    // A real closed JDBC connection fails before any DDL; no grant changes or fake HTTP response.
                    var closed = connections.open(); closed.close();
                    new RoundDatabase(() -> closed).prepare();
                    throw new IllegalStateException("Closed-connection failure was not observed");
                }
                new RoundDatabase(connections).prepare();
                require(count(connections, "payments_raw") == 0 && count(connections, "loaded_destination_objects") == 0,
                    "Preparation did not empty both local tables");
                item.put("emptyAfterPreparation", true);
            });
            List<Map<String, Object>> rounds = new ArrayList<>();
            report.put("rounds", rounds);
            report.put("preparations", preparations);
            try (var adapter = new LocalHandlerHttpAdapter(Map.of(
                    "/prepare", prepare, "/transform", new TransformUrlHandler(),
                    "/load", new LoadUrlHandler((run, source, rows) -> loader.load(run, source, rows), true),
                    "/query", new QueryUrlHandler(request -> query.query(request.groupBy().isEmpty()
                        ? RoundQueryService.Group.OVERALL : request.groupBy().getFirst() == QueryRequest.Dimension.STATE
                        ? RoundQueryService.Group.STATE : RoundQueryService.Group.HOSPITAL), true)), run -> {
                    require(run != null && run.matches("run-[A-Za-z0-9-]+"), "Invalid tracing run ID");
                    activeRun.compareAndSet(null, run);
                    require(run.equals(activeRun.get()), "Other client run rejected");
                })) {
                String priorRun = null;
                for (int index = 0; index < 2; index++) {
                    stage = "ROUND_" + (index + 1);
                    if (index == 1) require(count(connections, "payments_raw") == 998, "First round missing before second preparation");
                    activeRun.set(null);
                    int start = adapter.observations().size();
                    int exit = bash(adapter.baseUrl(), inputs.get(index), directory.resolve("round-" + (index + 1)));
                    require(exit == 0, "Bash round failed; stop without retry");
                    Path runDirectory = onlyRun(directory.resolve("round-" + (index + 1)));
                    JsonNode summary = JSON.readTree(runDirectory.resolve("summary.json").toFile());
                    String run = summary.path("runId").asText();
                    var observations = adapter.observations().subList(start, adapter.observations().size());
                    List<String> expectedOrder = new ArrayList<>(List.of("/prepare"));
                    for (int batch = 0; batch < (index == 0 ? 5 : 50); batch++) expectedOrder.addAll(List.of("/transform", "/load"));
                    expectedOrder.addAll(List.of("/query", "/query", "/query"));
                    require(observations.stream().map(item -> (String) item.get("path")).toList().equals(expectedOrder), "Unexpected handler order");
                    require(observations.stream().allMatch(item -> Integer.valueOf(200).equals(item.get("httpStatus"))), "Handler failed");
                    require("PASSED".equals(summary.path("status").asText()) && run.equals(activeRun.get()), "Summary mismatch");
                    var expected = sourceRows.get(index);
                    require(summary.path("acknowledgedRecords").asLong() == expected.size(), "Commit count mismatch");
                    verifyStored(connections, expected, inputs.get(index), run);
                    require(priorRun == null || countRun(connections, priorRun) == 0, "First-round records accumulated");
                    Map<String, Object> groupChecks = new LinkedHashMap<>();
                    for (var group : RoundQueryService.Group.values()) {
                        String label = group.name().toLowerCase(java.util.Locale.ROOT);
                        var payload = JSON.readTree(runDirectory.resolve("responses/query-" + label + ".json").toFile());
                        var reference = CsvAggregateReference.aggregate(expected, group);
                        CsvAggregateReference.verify(reference, payload.path("results"), group);
                        groupChecks.put(label, Map.of("status", "PASSED", "groupsChecked", reference.size(), "csvReference", reference));
                    }
                    Map<String, Object> verification = new LinkedHashMap<>();
                    verification.put("status", "PASSED"); verification.put("runId", run);
                    verification.put("inputSha256", sha256(inputs.get(index)));
                    verification.put("rows", expected.size()); verification.put("queries", groupChecks);
                    verification.put("all75FieldsAndProvenanceMatch", true);
                    verification.put("prepareRequests", observations.stream().filter(item -> "/prepare".equals(item.get("path"))).count());
                    verification.put("priorRunRows", priorRun == null ? null : countRun(connections, priorRun));
                    verification.put("referenceMethod", "Independent CSV BigDecimal sums and exact input labels; no SQL aggregate used as oracle");
                    save(runDirectory.resolve("prepare-handler-verification.json"), verification);
                    rounds.add(verification);
                    priorRun = run;
                    System.out.println("PASSED real-handler round " + (index + 1) + ": " + expected.size() + " rows; all CSV groups match");
                }
                stage = "PREPARATION_FAILURE_CASE";
                failPreparation.set(true); activeRun.set(null);
                int start = adapter.observations().size();
                int exit = bash(adapter.baseUrl(), inputs.getFirst(), directory.resolve("expected-preparation-failure"));
                var observed = adapter.observations().subList(start, adapter.observations().size());
                require(exit != 0 && observed.size() == 1 && "/prepare".equals(observed.getFirst().get("path"))
                    && Integer.valueOf(500).equals(observed.getFirst().get("httpStatus")), "Preparation failure did not stop the client");
                require(Files.isDirectory(Path.of(".local-round.lock")), "Failure lock was not retained");
                verifyStored(connections, sourceRows.get(1), inputs.get(1), priorRun);
                report.put("failureCase", Map.of("status", "PASSED", "fault", "REAL_CLOSED_JDBC_CONNECTION_BEFORE_DDL",
                    "prepareRequests", 1, "transformRequests", 0, "loadRequests", 0, "queryRequests", 0,
                    "roundTwoRowsUnchanged", 9998, "failureLockRetained", true));
                // Remove only this known empty lock after proving no downstream calls or data changes occurred.
                Files.delete(Path.of(".local-round.lock"));
                report.put("expectedFailureLockReconciledByHarness", true);
                report.put("handlerObservations", adapter.observations());
            }
            require(preparations.size() == 3, "Unexpected preparation attempts");
            report.put("status", "PASSED"); report.put("stage", "COMPLETE");
            System.out.println("ALL LOCAL PREPARE VALIDATION CHECKS PASSED; FUNCTIONAL ONLY, NOT BENCHMARK");
        } catch (Exception failure) {
            report.put("stage", stage); report.put("error", "LOCAL_PREPARE_VALIDATION_STOPPED_NO_RETRY");
            if (failure instanceof java.sql.SQLException sql) report.put("databaseErrorCode", sql.getErrorCode());
            System.err.println("Local Prepare validation stopped at " + stage + "; no retry; inspect the safe report");
        } finally { properties.clear(); }
        try {
            Files.createDirectories(directory);
            save(directory.resolve("verification.json"), report);
            System.out.println("Prepare validation report: " + directory.resolve("verification.json"));
        } catch (Exception failure) { System.err.println("Unable to save verification report"); System.exit(1); }
        if (!"PASSED".equals(report.get("status"))) System.exit(1);
    }

    private static Path input(String filename) throws Exception {
        Path path = Files.isRegularFile(Path.of("test-data", filename)) ? Path.of("test-data", filename) : Path.of(filename);
        return path.toRealPath();
    }
    private static Path onlyRun(Path root) throws Exception {
        try (var paths = Files.list(root)) {
            var runs = paths.filter(Files::isDirectory).toList(); require(runs.size() == 1, "Expected one new run");
            return runs.getFirst();
        }
    }
    private static int bash(String base, Path source, Path output) throws Exception {
        boolean windows = System.getProperty("os.name").toLowerCase(java.util.Locale.ROOT).contains("win");
        String bash = System.getenv().getOrDefault("TLQ_BASH", windows ? "C:/Program Files/Git/usr/bin/bash.exe" : "bash");
        String java = Path.of(System.getProperty("java.home"), "bin", windows ? "java.exe" : "java").toString();
        var process = new ProcessBuilder(bash, Path.of("scripts/tlq-round.sh").toAbsolutePath().toString(),
            "--csv", source.toString(), "--batch-size", "200", "--auth", "none", "--output-root", output.toString(),
            "--prepare-url", base + "/prepare", "--transform-url", base + "/transform",
            "--load-url", base + "/load", "--query-url", base + "/query").inheritIO();
        process.environment().put("TLQ_JAVA", java);
        process.environment().put("TLQ_AWS", "DO_NOT_CALL_AWS_IN_LOCAL_PREPARE_VALIDATION");
        process.environment().put("AWS_EC2_METADATA_DISABLED", "true");
        for (String name : List.of("DB_PASSWORD", "DB_SECRET_ARN", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN", "AWS_PROFILE", "AWS_DEFAULT_PROFILE")) {
            process.environment().remove(name);
        }
        return process.start().waitFor();
    }
    private static long count(JdbcLoadService.ConnectionFactory connections, String table) throws Exception {
        require(List.of("payments_raw", "loaded_destination_objects").contains(table), "Unexpected count table");
        try (var connection = connections.open(); var statement = connection.createStatement();
             var rows = statement.executeQuery("SELECT COUNT(*) FROM `" + table + "`")) {
            require(rows.next(), "Missing count"); return rows.getLong(1);
        }
    }
    private static long countRun(JdbcLoadService.ConnectionFactory connections, String run) throws Exception {
        try (var connection = connections.open(); var statement = connection.prepareStatement("SELECT COUNT(*) FROM payments_raw WHERE run_id = ?")) {
            statement.setString(1, run);
            try (var rows = statement.executeQuery()) { require(rows.next(), "Missing run count"); return rows.getLong(1); }
        }
    }
    private static void verifyStored(JdbcLoadService.ConnectionFactory connections, List<Map<String, String>> expected,
                                     Path source, String run) throws Exception {
        String columns = PaymentSchema.JSON_FIELDS.stream().map(field -> "`" + field + "`").collect(Collectors.joining(","));
        try (var connection = connections.open(); var statement = connection.createStatement();
             var rows = statement.executeQuery("SELECT run_id, source_object_key, " + columns + " FROM payments_raw ORDER BY id")) {
            int index = 0;
            while (rows.next()) {
                require(index < expected.size() && run.equals(rows.getString(1)), "Extra or stale row");
                require((source.getFileName() + "#batch-%06d".formatted(index / 200 + 1)).equals(rows.getString(2)), "Source trace mismatch");
                for (int field = 0; field < 75; field++) require(Objects.equals(
                    expected.get(index).get(PaymentSchema.JSON_FIELDS.get(field)), rows.getString(field + 3)), "Stored field mismatch");
                index++;
            }
            require(index == expected.size(), "Stored count mismatch");
        }
        require(count(connections, "loaded_destination_objects") == 0, "Tracker should remain empty");
    }
    private static void save(Path path, Object report) throws Exception {
        Files.writeString(path, JSON.writerWithDefaultPrettyPrinter().writeValueAsString(report), StandardCharsets.UTF_8,
            java.nio.file.StandardOpenOption.CREATE_NEW);
    }
    private static String sha256(Path path) throws Exception {
        return java.util.HexFormat.of().formatHex(java.security.MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(path)));
    }
    private static void require(boolean condition, String message) {
        if (!condition) throw new IllegalStateException(message);
    }
}
