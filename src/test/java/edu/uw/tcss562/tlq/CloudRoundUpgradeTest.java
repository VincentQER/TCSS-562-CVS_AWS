package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.lang.reflect.Proxy;
import java.nio.charset.StandardCharsets;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** New cloud boundaries only. JDBC and secret-reader doubles; no AWS/MySQL calls. */
class CloudRoundUpgradeTest {
    private final ObjectMapper json = new ObjectMapper();
    static final String ARN = "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/prepare-v2-ABCDEF";
    static Map<String, String> environment() {
        return new LinkedHashMap<>(Map.of("DB_HOST", "writer.example.rds.amazonaws.com", "DB_NAME", "tcss562_sync_v2",
            "DB_TABLE", "payments_raw", "DB_SECRET_ARN", ARN, "DB_SSL_MODE", "VERIFY_IDENTITY"));
    }
    Map<String, Object> event(String body, boolean encoded) {
        return Map.of("requestContext", Map.of("http", Map.of("method", "POST")),
            "headers", Map.of("content-type", "application/json", "x-tlq-run-id", "run-cloud-test"),
            "body", encoded ? Base64.getEncoder().encodeToString(body.getBytes(StandardCharsets.UTF_8)) : body,
            "isBase64Encoded", encoded);
    }

    @Test void cloudDdlCanOnlyRebuildV2AndRejectsOldAndLocalCatalogsBeforeWrites() throws Exception {
        var db = new RoundDatabaseTest(); db.catalog = RoundDatabase.CLOUD_DATABASE;
        RoundDatabase.cloud(db::connection).prepare();
        assertEquals(4, db.writes.size());
        assertEquals("DROP TABLE IF EXISTS `tcss562_sync_v2`.`payments_raw`", db.writes.get(0));
        assertEquals("DROP TABLE IF EXISTS `tcss562_sync_v2`.`loaded_destination_objects`", db.writes.get(1));
        assertTrue(db.writes.get(2).startsWith("CREATE TABLE IF NOT EXISTS `tcss562_sync_v2`.loaded_destination_objects"));
        assertTrue(db.writes.get(3).startsWith("CREATE TABLE IF NOT EXISTS `tcss562_sync_v2`.payments_raw"));
        for (String catalog : List.of("tcss562_sync", "tcss562_round_it")) {
            var wrong = new RoundDatabaseTest(); wrong.catalog = catalog;
            assertThrows(Exception.class, () -> RoundDatabase.cloud(wrong::connection).prepare());
            assertTrue(wrong.writes.isEmpty());
        }
    }

    @Test void acknowledgementBindsRunDatabaseAndRulesAndPreparationRunsOncePerRequest() throws Exception {
        for (boolean encoded : List.of(false, true)) {
            int[] calls = {0};
            var handler = new RoundPrepareUrlHandler(() -> calls[0]++);
            var response = handler.handleRequest(event("{\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":true}", encoded), null);
            assertEquals(200, response.get("statusCode"));
            var body = json.readTree((String) response.get("body"));
            assertEquals("PASSED", body.path("status").asText());
            assertEquals("run-cloud-test", body.path("runId").asText());
            assertEquals("tcss562_sync_v2", body.path("database").asText());
            assertEquals("teammate-payment-aggregates-v1", body.path("rulesVersion").asText());
            assertTrue(body.path("ddlElapsedMs").asDouble() >= 0);
            assertEquals(1, calls[0]);
        }
    }

    @Test void callerCannotSupplyIdentifiersSqlCredentialsOrAnUnacknowledgedWrite() {
        var handler = new RoundPrepareUrlHandler(() -> fail("Must reject before preparing"));
        for (String body : List.of("{}", "{\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":false}",
                "{\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":true,\"database\":\"tcss562_sync\"}",
                "{\"operation\":\"prepare\",\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":true}",
                "{\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":true} {}")) {
            assertEquals(400, handler.handleRequest(event(body, false), null).get("statusCode"));
        }
    }

    @Test void partialPreparationFailureIsRedactedAndNeverRetried() throws Exception {
        int[] calls = {0};
        var handler = new RoundPrepareUrlHandler(() -> { calls[0]++; throw new java.sql.SQLException("password=DO_NOT_EXPOSE"); });
        var response = handler.handleRequest(event("{\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":true}", false), null);
        assertEquals(500, response.get("statusCode"));
        var payload = json.readTree((String) response.get("body"));
        assertTrue(payload.path("possiblePartialDdl").asBoolean());
        assertFalse(payload.path("retryable").asBoolean(true));
        assertFalse(response.toString().contains("DO_NOT_EXPOSE"));
        assertEquals(1, calls[0]);
    }

    @Test void configurationRejectsMasterLocalPlaintextWrongRegionAndOldDatabase() {
        assertDoesNotThrow(() -> RoundPrepareUrlHandler.validateEnvironment(environment()));
        for (var change : List.of(Map.entry("DB_NAME", "tcss562_sync"), Map.entry("DB_SSL_MODE", "REQUIRED"),
                Map.entry("DB_SECRET_REGION", "us-west-2"), Map.entry("MASTER_SECRET_ARN", ARN),
                Map.entry("DB_PASSWORD", "synthetic"), Map.entry("DB_SECRET_ARN", "arn:aws:secretsmanager:us-east-2:803964124311:secret:rds!cluster-master"))) {
            var env = environment(); env.put(change.getKey(), change.getValue());
            assertThrows(IllegalStateException.class, () -> RoundPrepareUrlHandler.validateEnvironment(env));
        }
    }

    @Test void preparationConnectsWithoutExistingTableMetadataButRejectsMasterUsername() throws Exception {
        int[] connects = {0};
        var factory = MysqlConnectionFactory.fromEnvironment(environment(), (arn, region) ->
                "{\"username\":\"tlq_prepare_v2\",\"password\":\"synthetic-only\"}", System::nanoTime,
            (url, properties) -> {
                connects[0]++;
                assertEquals("tlq_prepare_v2", properties.getProperty("user"));
                assertTrue(url.endsWith("/tcss562_sync_v2"));
                return preparationConnection();
            });
        try (var connection = factory.openForRoundPreparation()) { assertNotNull(connection); }
        assertEquals(1, connects[0]);
        var master = MysqlConnectionFactory.fromEnvironment(environment(), (arn, region) ->
                "{\"username\":\"tlq_admin\",\"password\":\"synthetic-only\"}", System::nanoTime,
            (url, properties) -> { fail("Master credential must never connect"); return null; });
        assertThrows(java.sql.SQLException.class, master::openForRoundPreparation);
    }

    Connection preparationConnection() {
        return (Connection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{Connection.class},
            (p, method, args) -> switch (method.getName()) {
                case "getCatalog" -> "tcss562_sync_v2";
                case "createStatement" -> Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{Statement.class},
                    (s, m, a) -> switch (m.getName()) {
                        case "executeQuery" -> Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{ResultSet.class},
                            (r, rm, ra) -> switch (rm.getName()) {
                                case "next" -> true;
                                case "getString" -> "tlq_prepare_v2@%";
                                case "close" -> null;
                                default -> throw new UnsupportedOperationException(rm.getName());
                            });
                        case "close" -> null;
                        default -> throw new UnsupportedOperationException(m.getName());
                    });
                case "close" -> null;
                default -> throw new UnsupportedOperationException(method.getName());
            });
    }

    @Test void applicationTargetGuardOnlyAcceptsV2() {
        for (String db : List.of("tcss562_sync_v2", "tcss562_sync", "tcss562_round_it")) {
            var env = environment(); env.put("DB_NAME", db);
            assertEquals(db.equals("tcss562_sync_v2"), MysqlConnectionFactory.fromEnvironment(env,
                (arn, region) -> { fail("Must not read any secret"); return null; }, System::nanoTime,
                (url, properties) -> { fail("Must not connect"); return null; }).isProjectRoundTarget());
        }
    }
}
