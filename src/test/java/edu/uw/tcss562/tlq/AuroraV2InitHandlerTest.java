package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.lang.reflect.Proxy;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** Only new v2 bootstrap behavior. Secret and JDBC doubles; no cloud/database connection. */
class AuroraV2InitHandlerTest {
    static final String MARKER = "synthetic-only-'\\-not-a-real-password";
    static final Map<String, Object> INITIALIZE = Map.of("operation", "initialize-v2", "acknowledgeDdlAutoCommit", true);
    static Map<String, String> environment() {
        String prefix = AuroraV2InitHandler.PREFIX;
        return new LinkedHashMap<>(Map.of("DB_HOST", AuroraV2InitHandler.HOST, "DB_NAME", "tcss562_sync_v2",
            "DB_TABLE", "payments_raw", "AWS_REGION", "us-east-2", "AWS_LAMBDA_FUNCTION_NAME", "tcss562-sync-init",
            "MASTER_SECRET_ARN", prefix + "rds!cluster-fixture-ABCDEF", "PREPARE_SECRET_ARN", prefix + "tcss562-sync/prepare-v2-ABCDEF",
            "LOAD_SECRET_ARN", prefix + "tcss562-sync/load-uAT5Wu", "QUERY_SECRET_ARN", prefix + "tcss562-sync/query-j7vk3K"));
    }

    static class Jdbc {
        boolean schemaExists, prepareUserExists, missingLoad, missingQuery, unsafeSqlMode, extraPreparePrivilege, globalPreparePrivilege, nonempty;
        int failWriteAt, opens, passwordBindings;
        List<String> writes = new ArrayList<>(), reads = new ArrayList<>(), connections = new ArrayList<>();
        List<String> secretReads = new ArrayList<>();

        String secret(String arn, String region) throws Exception {
            secretReads.add(arn); assertEquals("us-east-2", region);
            String user = arn.contains("rds!") ? "tlq_admin" : arn.contains("prepare-v2") ? "tlq_prepare_v2"
                : arn.contains("/load-") ? "tlq_load" : "tlq_query";
            return new ObjectMapper().writeValueAsString(Map.of("username", user, "password", MARKER));
        }
        AuroraV2InitHandler handler(Map<String, String> env) {
            return new AuroraV2InitHandler(env, (arn, region) -> {
                try { return secret(arn, region); } catch (Exception failure) { throw new IllegalStateException(); }
            }, (url, properties) -> {
                assertEquals("VERIFY_IDENTITY", properties.getProperty("sslMode"));
                assertEquals("false", properties.getProperty("autoReconnect"));
                assertEquals("false", properties.getProperty("useServerPrepStmts"));
                assertEquals(MARKER, properties.getProperty("password"));
                opens++; connections.add(url);
                return connection(properties.getProperty("user"));
            });
        }
        void write(String sql) throws SQLException {
            writes.add(sql);
            if (writes.size() == failWriteAt) throw new SQLException(MARKER);
        }
        Connection connection(String user) {
            return proxy(Connection.class, (p, m, a) -> switch (m.getName()) {
                case "close", "setReadOnly", "getWarnings" -> null;
                case "getCatalog" -> "tcss562_sync_v2";
                case "createStatement" -> proxy(Statement.class, (sp, sm, sa) -> switch (sm.getName()) {
                    case "execute" -> { write((String) sa[0]); yield true; }
                    case "executeQuery" -> query((String) sa[0], new HashMap<>(), user);
                    case "getWarnings", "close" -> null;
                    default -> throw new UnsupportedOperationException(sm.getName());
                });
                case "prepareStatement" -> {
                    String sql = (String) a[0];
                    Map<Integer, String> parameters = new HashMap<>();
                    yield proxy(PreparedStatement.class, (sp, sm, sa) -> switch (sm.getName()) {
                        case "setString" -> {
                            parameters.put((int) sa[0], (String) sa[1]);
                            if (sql.startsWith("CREATE USER")) { assertEquals(MARKER, sa[1]); passwordBindings++; }
                            yield null;
                        }
                        case "execute" -> { write(sql); yield true; }
                        case "executeQuery" -> query(sql, parameters, user);
                        case "getWarnings", "close" -> null;
                        default -> throw new UnsupportedOperationException(sm.getName());
                    });
                }
                default -> throw new UnsupportedOperationException(m.getName());
            });
        }
        ResultSet query(String sql, Map<Integer, String> parameters, String user) {
            reads.add(sql);
            List<Object[]> rows = new ArrayList<>();
            if (sql.startsWith("SELECT CURRENT_USER(), @@")) rows.add(new Object[]{"tlq_admin@%", "InnoDB", unsafeSqlMode ? "NO_BACKSLASH_ESCAPES" : "STRICT_TRANS_TABLES"});
            else if (sql.startsWith("SELECT CURRENT_USER(), DATABASE")) rows.add(new Object[]{user + "@%", "tcss562_sync_v2"});
            else if (sql.contains("information_schema.SCHEMATA")) rows.add(new Object[]{schemaExists ? 1L : 0L});
            else if (sql.contains("mysql.user")) {
                String value = parameters.get(1);
                long count = value.equals("tlq_prepare_v2") ? (prepareUserExists ? 1 : 0)
                    : value.equals("tlq_load") ? (missingLoad ? 0 : 1) : (missingQuery ? 0 : 1);
                rows.add(new Object[]{count});
            } else if (sql.contains("information_schema.TABLE_PRIVILEGES")) {
                if (user.equals("tlq_prepare_v2")) {
                    for (String table : List.of("payments_raw", "loaded_destination_objects")) {
                        for (String privilege : List.of("CREATE", "DROP")) rows.add(new Object[]{"tcss562_sync_v2", table, privilege, "NO"});
                    }
                    if (extraPreparePrivilege) rows.add(new Object[]{"tcss562_sync", "payments_raw", "SELECT", "NO"});
                } else {
                    rows.add(new Object[]{"tcss562_sync_v2", "payments_raw", "SELECT", "NO"});
                    if (user.equals("tlq_load")) rows.add(new Object[]{"tcss562_sync_v2", "payments_raw", "INSERT", "NO"});
                }
            } else if (sql.contains("information_schema.USER_PRIVILEGES")) rows.add(new Object[]{globalPreparePrivilege ? 1L : 0L});
            else rows.add(new Object[]{sql.contains("information_schema.") ? 0L : nonempty ? 1L : 0L});
            AtomicInteger index = new AtomicInteger(-1);
            return proxy(ResultSet.class, (p, m, a) -> switch (m.getName()) {
                case "next" -> index.incrementAndGet() < rows.size();
                case "getString" -> (String) rows.get(index.get())[(int) a[0] - 1];
                case "getLong" -> ((Number) rows.get(index.get())[(int) a[0] - 1]).longValue();
                case "close" -> null;
                default -> throw new UnsupportedOperationException(m.getName());
            });
        }
    }

    @SuppressWarnings("unchecked")
    static <T> T proxy(Class<T> type, java.lang.reflect.InvocationHandler handler) {
        return (T) Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[]{type}, handler);
    }

    @Test void requiresExactExplicitRequestAndNeverAcceptsCallerSelectedTargets() {
        var jdbc = new Jdbc(); var handler = jdbc.handler(environment());
        for (Map<String, Object> event : List.<Map<String, Object>>of(Map.of(), Map.of("operation", "initialize-v2"),
                Map.of("operation", "initialize-v2", "acknowledgeDdlAutoCommit", true, "database", "tcss562_sync"),
                Map.of("operation", "verify-v2", "password", MARKER))) {
            assertEquals("REJECTED", handler.handleRequest(event, null).get("status"));
        }
        assertTrue(jdbc.secretReads.isEmpty()); assertEquals(0, jdbc.opens);
    }

    @Test void rejectsOtherHostOldDatabaseWrongFunctionAndPlaintextConfigurationBeforeSecretReads() {
        for (var change : List.of(Map.entry("DB_HOST", "other.cluster.us-east-2.rds.amazonaws.com"),
                Map.entry("DB_NAME", "tcss562_sync"), Map.entry("AWS_REGION", "us-west-2"),
                Map.entry("AWS_LAMBDA_FUNCTION_NAME", "tcss562-sync-prepare-round"), Map.entry("DB_PASSWORD", MARKER),
                Map.entry("PREPARE_SECRET_ARN", AuroraV2InitHandler.PREFIX + "tcss562-sync/load-uAT5Wu"))) {
            var env = environment(); env.put(change.getKey(), change.getValue());
            var jdbc = new Jdbc(); var response = jdbc.handler(env).handleRequest(INITIALIZE, null);
            assertEquals("VALIDATE_CONFIGURATION", response.get("stage"));
            assertTrue(jdbc.secretReads.isEmpty()); assertEquals(0, jdbc.opens);
        }
    }

    @Test void createsOnlyV2WithSecretBoundPasswordAndExactTableGrantsLeavingOldUsersAndDataAlone() {
        var jdbc = new Jdbc(); var response = jdbc.handler(environment()).handleRequest(INITIALIZE, null);
        assertEquals("INITIALIZED", response.get("status")); assertEquals("COMPLETE", response.get("stage"));
        assertEquals(8, jdbc.writes.size()); assertEquals(1, jdbc.passwordBindings); assertEquals(1, jdbc.opens);
        assertTrue(jdbc.writes.getFirst().startsWith("CREATE DATABASE `tcss562_sync_v2`"));
        assertTrue(jdbc.writes.get(1).startsWith("CREATE TABLE IF NOT EXISTS `tcss562_sync_v2`.loaded_destination_objects"));
        assertTrue(jdbc.writes.get(2).startsWith("CREATE TABLE IF NOT EXISTS `tcss562_sync_v2`.payments_raw"));
        assertEquals("CREATE USER 'tlq_prepare_v2'@'%' IDENTIFIED BY ? REQUIRE SSL", jdbc.writes.get(3));
        assertTrue(jdbc.writes.stream().noneMatch(sql -> sql.contains(MARKER) || sql.contains("`tcss562_sync`.")
            || sql.startsWith("DROP ") || sql.startsWith("ALTER ") || sql.startsWith("INSERT ")));
        assertTrue(jdbc.writes.stream().filter(sql -> sql.startsWith("GRANT")).allMatch(sql -> sql.contains("ON `tcss562_sync_v2`.")));
        assertEquals(1, jdbc.writes.stream().filter(sql -> sql.startsWith("CREATE USER")).count());
        assertEquals(List.of(environment().get("MASTER_SECRET_ARN"), environment().get("PREPARE_SECRET_ARN")), jdbc.secretReads);
        assertFalse(response.toString().contains(MARKER)); assertEquals(false, response.get("retryable"));
    }

    @Test void existingDatabaseOrPrepareUserStopsBeforeAnyDdlAndNeverRetries() {
        for (boolean existingSchema : List.of(true, false)) {
            var jdbc = new Jdbc(); jdbc.schemaExists = existingSchema; jdbc.prepareUserExists = !existingSchema;
            var response = jdbc.handler(environment()).handleRequest(INITIALIZE, null);
            assertEquals("STOP_EXISTING_OBJECT", response.get("status"));
            assertEquals(false, response.get("ddlMayHaveCommitted"));
            assertTrue(jdbc.writes.isEmpty()); assertEquals(1, jdbc.opens);
        }
    }

    @Test void missingExistingApplicationUserStopsRatherThanRecreatingOrChangingIt() {
        for (boolean load : List.of(true, false)) {
            var jdbc = new Jdbc(); jdbc.missingLoad = load; jdbc.missingQuery = !load;
            assertEquals("STOP_APPLICATION_USER_MISMATCH", jdbc.handler(environment()).handleRequest(INITIALIZE, null).get("status"));
            assertTrue(jdbc.writes.isEmpty());
        }
    }

    @Test void sqlModeMismatchStopsBeforeDdl() {
        var jdbc = new Jdbc(); jdbc.unsafeSqlMode = true;
        var response = jdbc.handler(environment()).handleRequest(INITIALIZE, null);
        assertEquals("CHECK_ADMIN_AND_ENGINE", response.get("stage")); assertTrue(jdbc.writes.isEmpty());
    }

    @Test void partialDdlFailureIsRedactedHasNoRollbackClaimAndDoesNotRepeatWrites() {
        var jdbc = new Jdbc(); jdbc.failWriteAt = 5;
        var response = jdbc.handler(environment()).handleRequest(INITIALIZE, null);
        assertEquals("FAILED", response.get("status")); assertEquals("GRANT_V2_TABLE_PRIVILEGES", response.get("stage"));
        assertEquals(true, response.get("ddlMayHaveCommitted")); assertEquals(false, response.get("retryable"));
        assertEquals(5, jdbc.writes.size()); assertEquals(1, jdbc.opens); assertFalse(response.toString().contains(MARKER));
    }

    @Test void verificationUsesOnlyThreeApplicationSecretsIsReadOnlyAndWorksWithoutMasterArn() {
        var env = environment(); env.remove("MASTER_SECRET_ARN");
        var jdbc = new Jdbc(); var response = jdbc.handler(env).handleRequest(Map.of("operation", "verify-v2"), null);
        assertEquals("VERIFIED", response.get("status")); assertEquals(false, response.get("ddlMayHaveCommitted"));
        assertEquals(3, jdbc.secretReads.size()); assertTrue(jdbc.secretReads.stream().noneMatch(arn -> arn.contains("rds!")));
        assertTrue(jdbc.writes.isEmpty()); assertEquals(3, jdbc.opens);
        assertTrue(jdbc.connections.stream().allMatch(url -> url.endsWith("/tcss562_sync_v2")));
        assertTrue(jdbc.reads.stream().noneMatch(sql -> sql.contains("FROM `tcss562_sync`.")));
    }

    @Test void verificationRejectsExtraPreparationTableOrGlobalPrivilegeAndNonemptyBootstrapTables() {
        for (int mode : List.of(0, 1, 2)) {
            var jdbc = new Jdbc(); jdbc.extraPreparePrivilege = mode == 0; jdbc.globalPreparePrivilege = mode == 1; jdbc.nonempty = mode == 2;
            assertEquals("FAILED", jdbc.handler(environment()).handleRequest(Map.of("operation", "verify-v2"), null).get("status"));
            assertTrue(jdbc.writes.isEmpty());
        }
    }

    @Test void secretFailureOrWrongUsernameNeverConnectsAndNeverExposesDetails() {
        for (boolean failure : List.of(true, false)) {
            var handler = new AuroraV2InitHandler(environment(), (arn, region) -> {
                if (failure) throw new IllegalStateException(MARKER);
                return "{\"username\":\"root\",\"password\":\"synthetic-only\"}";
            }, (url, props) -> { fail("Must not connect"); return null; });
            var response = handler.handleRequest(INITIALIZE, null);
            assertEquals("READ_INITIALIZATION_SECRETS", response.get("stage"));
            assertEquals(false, response.get("ddlMayHaveCommitted")); assertFalse(response.toString().contains(MARKER));
        }
    }
}
