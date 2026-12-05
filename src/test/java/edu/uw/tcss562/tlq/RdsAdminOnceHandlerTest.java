package edu.uw.tcss562.tlq;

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
import java.util.Set;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** JDBC/Secret doubles only. No AWS, socket, SQL server, or real credential access. */
class RdsAdminOnceHandlerTest {
    static final String ID = "5e6b89e2-135f-4fea-a194-e9b386be5880";
    static final String PASSWORD = "Aa7!" + "0123456789abcdef".repeat(4);
    static final String LEAK = "synthetic-secret-MUST-NOT-APPEAR";
    static Map<String, String> env() {
        return new LinkedHashMap<>(Map.of("AWS_REGION", "us-east-2", "AWS_LAMBDA_FUNCTION_NAME", RdsAdminOnceHandler.FUNCTION,
            "DB_HOST", RdsAdminOnceHandler.HOST, "DB_NAME", RdsAdminOnceHandler.DATABASE, "DB_SSL_MODE", "VERIFY_IDENTITY",
            "MASTER_SECRET_ARN", RdsAdminOnceHandler.MASTER, "INITIALIZATION_ID", ID));
    }
    static class Fixture implements RdsAdminOnceHandler.Store {
        Map<String, DatabaseCredentials> secrets = new LinkedHashMap<>();
        Map<String, String> owners = new HashMap<>();
        Set<String> accounts = new java.util.HashSet<>();
        List<String> reads = new ArrayList<>(), writes = new ArrayList<>(), secretReads = new ArrayList<>();
        Map<String, String> userPasswords = new HashMap<>();
        int opens, creates, failCreateAt, failWriteAt;
        boolean schemaExists, tlsMissing, tlsFailure, unsafeMode, extraPrivilege, routineGrant, nullResults, nonempty, staleSecret, missingTlq, missingTlqUnused, busy, wrongAppUser, badSsl, extraIndex, warning;
        @Override public RdsAdminOnceHandler.Metadata describe(String name) {
            if (!secrets.containsKey(name)) return null;
            return new RdsAdminOnceHandler.Metadata(RdsAdminOnceHandler.PREFIX + name + "-ABC123", owners.get(name));
        }
        @Override public DatabaseCredentials read(String arn) {
            secretReads.add(arn);
            if (arn.equals(RdsAdminOnceHandler.MASTER)) return new DatabaseCredentials("admin", PASSWORD);
            String name = arn.substring(RdsAdminOnceHandler.PREFIX.length(), arn.length() - 7);
            var c = secrets.get(name);
            return staleSecret ? new DatabaseCredentials(c.username, "Aa7!" + "f".repeat(64)) : c;
        }
        @Override public String create(String role, DatabaseCredentials credential, String initializationId) {
            String name = RdsAdminOnceHandler.name(role);
            assertFalse(secrets.containsKey(name));
            creates++; secrets.put(name, credential); owners.put(name, initializationId);
            // Simulate an accepted service write followed by a lost response.
            if (creates == failCreateAt) throw new IllegalStateException(LEAK);
            return describe(name).arn();
        }
        RdsAdminOnceHandler handler() { return handler(env()); }
        RdsAdminOnceHandler handler(Map<String, String> config) {
            return new RdsAdminOnceHandler(config, this, (url, props) -> {
                assertEquals("VERIFY_IDENTITY", props.getProperty("sslMode"));
                assertEquals("false", props.getProperty("fallbackToSystemTrustStore"));
                assertEquals("file:/var/task/rds-truststore.p12", props.getProperty("trustCertificateKeyStoreUrl"));
                assertEquals("false", props.getProperty("autoReconnect"));
                assertFalse(url.contains(PASSWORD)); assertFalse(url.contains("password"));
                assertTrue(url.startsWith("jdbc:mysql://" + RdsAdminOnceHandler.HOST + ":3306/"));
                if (tlsFailure) throw new SQLException(LEAK, "08001", 123);
                String user = props.getProperty("user");
                if (!user.equals("admin")) assertEquals(userPasswords.get(user), props.getProperty("password"));
                opens++;
                return connection(user);
            }, () -> PASSWORD);
        }
        void write(String sql) throws SQLException {
            writes.add(sql);
            if (failWriteAt == writes.size()) throw new SQLException(LEAK, "HY000", 42);
            if (sql.startsWith("CREATE DATABASE")) schemaExists = true;
        }
        Connection connection(String user) {
            return proxy(Connection.class, (p, m, a) -> switch (m.getName()) {
                case "close", "getWarnings" -> null;
                case "getCatalog" -> RdsAdminOnceHandler.DATABASE;
                case "createStatement" -> proxy(Statement.class, (s, sm, sa) -> switch (sm.getName()) {
                    case "close" -> null;
                    case "getWarnings" -> warning ? new java.sql.SQLWarning(LEAK) : null;
                    case "executeQuery" -> query((String) sa[0], user);
                    case "execute" -> { write((String) sa[0]); yield true; }
                    default -> throw new UnsupportedOperationException(sm.getName());
                });
                case "prepareStatement" -> {
                    String sql = (String) a[0];
                    Map<Integer, String> parameters = new HashMap<>();
                    yield proxy(PreparedStatement.class, (s, sm, sa) -> switch (sm.getName()) {
                        case "setString" -> { parameters.put((Integer) sa[0], (String) sa[1]); yield null; }
                        case "close", "getWarnings" -> null;
                        case "execute" -> {
                            assertTrue(sql.startsWith("CREATE USER 'tlq_")); assertFalse(sql.contains(PASSWORD));
                            String accountRole = sql.split("'")[1].replace("tlq_", "").replace("_rds", "");
                            assertEquals(secrets.get(RdsAdminOnceHandler.name(accountRole)).password, parameters.get(1));
                            write(sql);
                            String name = sql.split("'")[1]; accounts.add(name); userPasswords.put(name, parameters.get(1));
                            yield true;
                        }
                        default -> throw new UnsupportedOperationException(sm.getName());
                    });
                }
                default -> throw new UnsupportedOperationException(m.getName());
            });
        }
        ResultSet query(String sql, String user) {
            reads.add(sql); List<List<String>> data = new ArrayList<>();
            if (sql.equals("SELECT @@SESSION.character_set_results") && nullResults) {
                data.add(java.util.Arrays.asList((String) null));
            } else if (sql.startsWith("SHOW SESSION")) {
                if (!tlsMissing) data.addAll(List.of(List.of("Ssl_version", "TLSv1.3"), List.of("Ssl_cipher", "TLS_AES_256_GCM_SHA384")));
            } else if (sql.equals("SHOW GRANTS FOR CURRENT_USER")) {
                String to = " TO `" + user + "`@`%`";
                data.add(List.of("GRANT USAGE ON *.*" + to));
                if (user.contains("prepare")) for (String table : List.of("payments_raw", "loaded_destination_objects"))
                    data.add(List.of("GRANT CREATE, DROP ON `" + RdsAdminOnceHandler.DATABASE + "`.`" + table + "`" + to));
                else data.add(List.of("GRANT " + (user.contains("load") ? "SELECT, INSERT" : "SELECT")
                    + " ON `" + RdsAdminOnceHandler.DATABASE + "`.`payments_raw`" + to));
                if (routineGrant) data.add(List.of("GRANT EXECUTE ON PROCEDURE `other`.`procedure`" + to));
            } else if (sql.contains("information_schema.STATISTICS")) {
                data.addAll(List.of(List.of("PRIMARY", "id", "FULL", "0"),
                    List.of("idx_payments_raw_recipient_state", "recipientState", "FULL", "1"),
                    List.of("idx_payments_raw_teaching_hospital_name", "teachingHospitalName", "255", "1")));
                if (extraIndex) data.add(List.of("extra", "run_id", "FULL", "1"));
            } else if (sql.startsWith("SELECT ENGINE FROM")) data.add(List.of("InnoDB"));
            else if (sql.startsWith("SELECT TABLE_COLLATION") || sql.startsWith("SELECT DEFAULT_COLLATION_NAME")) data.add(List.of("utf8mb4_0900_ai_ci"));
            else if (sql.startsWith("SELECT DEFAULT_CHARACTER_SET_NAME")) data.add(List.of("utf8mb4"));
            else if (sql.contains("information_schema.COLUMNS")) data.add(List.of(sql.contains("CHARACTER_SET_NAME") ? "0" : "79"));
            else if (sql.contains("SELECT SCHEMA_NAME,")) data.add(List.of("tlq", "utf8mb4", "utf8mb4_0900_ai_ci"));
            else if (sql.contains("information_schema.TABLE_PRIVILEGES")) {
                String role = user.contains("prepare") ? "prepare" : user.contains("load") ? "load" : "query";
                if (role.equals("prepare")) for (String table : List.of("payments_raw", "loaded_destination_objects"))
                    for (String privilege : List.of("CREATE", "DROP")) data.add(List.of(RdsAdminOnceHandler.DATABASE, table, privilege, "NO"));
                else for (String privilege : role.equals("load") ? List.of("SELECT", "INSERT") : List.of("SELECT"))
                    data.add(List.of(RdsAdminOnceHandler.DATABASE, "payments_raw", privilege, "NO"));
                if (extraPrivilege) data.add(List.of(RdsAdminOnceHandler.DATABASE, "loaded_destination_objects", "INSERT", "NO"));
            } else {
                String value;
                if (sql.equals("SELECT CURRENT_USER()")) value = wrongAppUser && !user.equals("admin") ? "wrong@%" : user + "@%";
                else if (sql.equals("SELECT VERSION()")) value = "8.4.11";
                else if (sql.contains("sql_mode")) value = unsafeMode ? "NO_BACKSLASH_ESCAPES" : "STRICT_TRANS_TABLES,NO_ENGINE_SUBSTITUTION";
                else if (sql.contains("collation")) value = "utf8mb4_0900_ai_ci";
                else if (sql.contains("character_set")) value = "utf8mb4";
                else if (sql.contains("default_storage_engine")) value = "InnoDB";
                else if (sql.contains("time_zone")) value = "UTC";
                else if (sql.contains("lower_case_table_names")) value = "0";
                else if (sql.contains("GET_LOCK")) value = busy ? "0" : "1";
                else if (sql.contains("SCHEMA_NAME = 'tlq'")) value = missingTlq ? "0" : "1";
                else if (sql.contains("information_schema.SCHEMATA")) value = schemaExists ? "1" : "0";
                else if (sql.contains("FROM mysql.user") && sql.contains("User IN")) value = String.valueOf(accounts.size());
                else if (sql.contains("FROM mysql.user")) value = badSsl ? "0" : "1";
                else if (sql.equals("SELECT CURRENT_ROLE()")) value = "NONE";
                else if (sql.contains("PRIVILEGES") || sql.contains("APPLICABLE_ROLES")) value = "0";
                else if (sql.contains("SELECT COUNT(*) FROM `")) value = nonempty ? "1" : "0";
                else throw new AssertionError("Unhandled synthetic query: " + sql);
                data.add(List.of(value));
            }
            int[] index = {-1};
            return proxy(ResultSet.class, (r, rm, ra) -> switch (rm.getName()) {
                case "next" -> ++index[0] < data.size();
                case "getString" -> data.get(index[0]).get((Integer) ra[0] - 1);
                case "close" -> null;
                default -> throw new UnsupportedOperationException(rm.getName());
            });
        }
        Map<String, Object> initialization() {
            var inspection = handler().handleRequest(Map.of("operation", "inspect"), null);
            assertEquals("INSPECTED", inspection.get("status"));
            return Map.of("operation", "initialize", "inspectionSha256", inspection.get("inspectionSha256"),
                "approvedCharset", "utf8mb4", "approvedCollation", "utf8mb4_0900_ai_ci",
                "acknowledgeDdlAutoCommit", true, "acknowledgeNoAutomaticRetry", true);
        }
    }
    @SuppressWarnings("unchecked") static <T> T proxy(Class<T> type, java.lang.reflect.InvocationHandler handler) {
        return (T) Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[]{type}, handler);
    }
    @Test void inspectUsesOnlySelectShowAndMetadataNoLocksWritesOrAppSecretContents() {
        var f = new Fixture(); var result = f.handler().handleRequest(Map.of("operation", "inspect"), null);
        assertEquals("INSPECTED", result.get("status")); assertEquals(false, result.get("writesMayHaveCommitted"));
        assertTrue(f.writes.isEmpty()); assertEquals(0, f.creates);
        assertEquals(List.of(RdsAdminOnceHandler.MASTER), f.secretReads);
        assertTrue(f.reads.stream().allMatch(q -> (q.startsWith("SELECT ") || q.startsWith("SHOW ")) && !q.contains("GET_LOCK")));
        assertFalse(result.toString().contains(PASSWORD));
    }
    @Test void connectorResultsCharsetNullIsPreservedAndDoesNotCauseInitializationFailure() {
        var f = new Fixture(); f.nullResults = true;
        var inspect = f.handler().handleRequest(Map.of("operation", "inspect"), null);
        assertEquals("INSPECTED", inspect.get("status"));
        var snapshot = (Map<?, ?>) inspect.get("inspection");
        assertTrue(snapshot.containsKey("character_set_results")); assertNull(snapshot.get("character_set_results"));
        assertTrue(f.writes.isEmpty());
        assertEquals("INITIALIZED", f.handler().handleRequest(f.initialization(), null).get("status"));
    }
    @Test void initializePersistsCredentialsFirstBindsPasswordsAndGrantsExactTablesWithoutResettingAnything() {
        var f = new Fixture(); var result = f.handler().handleRequest(f.initialization(), null);
        assertEquals("INITIALIZED", result.get("status"), result.toString());
        assertEquals(3, f.creates); assertEquals(3, f.accounts.size()); assertEquals(10, f.writes.size());
        assertEquals(3, f.secrets.size()); assertTrue(f.writes.stream().noneMatch(q -> q.startsWith("DROP ") || q.startsWith("ALTER ") || q.contains("IF NOT EXISTS")));
        assertFalse(result.toString().contains(PASSWORD));
        assertEquals(f.secrets.get(RdsAdminOnceHandler.name("load")).password, f.userPasswords.get("tlq_load_rds"));
        assertTrue(f.writes.stream().anyMatch(q -> q.contains("loaded_destination_objects` TO 'tlq_prepare_rds'")));
        assertTrue(f.writes.stream().noneMatch(q -> q.startsWith("GRANT") && q.contains("loaded_destination_objects") && !q.contains("tlq_prepare_rds")));
    }
    @Test void lostSecretResponseRetainsDurableEvidenceAndSecondInitializationCannotWrite() {
        var f = new Fixture(); var event = f.initialization(); f.failCreateAt = 1;
        var first = f.handler().handleRequest(event, null);
        assertEquals("STOPPED", first.get("status")); assertEquals(true, first.get("writesMayHaveCommitted"));
        assertEquals(false, first.get("ddlMayHaveCommitted")); assertEquals(1, f.secrets.size()); assertTrue(f.accounts.isEmpty());
        assertEquals(List.of(RdsAdminOnceHandler.name("prepare")), first.get("attemptedSecretNames"));
        var second = f.handler().handleRequest(f.initialization(), null);
        assertEquals("STOPPED", second.get("status")); assertEquals(1, f.creates); assertTrue(f.writes.isEmpty());
        assertFalse(first.toString().contains(LEAK));
    }
    @Test void partialDdlDoesNotRetryRollbackDeleteOrLoseTheCredentialSource() {
        var f = new Fixture(); var event = f.initialization(); f.failWriteAt = 5;
        var result = f.handler().handleRequest(event, null);
        assertEquals("STOPPED", result.get("status")); assertEquals(true, result.get("ddlMayHaveCommitted"));
        assertEquals(3, f.secrets.size()); assertEquals(5, f.writes.size());
        for (String account : f.accounts) assertTrue(f.secrets.values().stream().anyMatch(c -> c.username.equals(account) && c.password.equals(f.userPasswords.get(account))));
        assertFalse(result.toString().contains(LEAK)); assertFalse(result.toString().contains(PASSWORD));
        int writes = f.writes.size();
        assertEquals("STOPPED", f.handler().handleRequest(f.initialization(), null).get("status")); assertEquals(writes, f.writes.size());
    }
    @Test void existingSchemaAccountOrSecretStopsBeforeAnyWrite() {
        for (int mode = 0; mode < 3; mode++) {
            var f = new Fixture();
            if (mode == 0) f.schemaExists = true;
            if (mode == 1) f.accounts.add("tlq_query_rds");
            if (mode == 2) f.create("query", new DatabaseCredentials("tlq_query_rds", PASSWORD), ID);
            int before = f.creates;
            assertEquals("STOPPED", f.handler().handleRequest(f.initialization(), null).get("status"));
            assertEquals(before, f.creates); assertTrue(f.writes.isEmpty());
        }
    }
    @Test void staleInspectionModeConflictBusyLockAndMissingTlqStopWithoutWrites() {
        for (int mode = 0; mode < 4; mode++) {
            var f = new Fixture(); var event = f.initialization();
            if (mode == 0) f.unsafeMode = true;
            if (mode == 1) f.busy = true;
            if (mode == 2) f.missingTlq = true;
            if (mode == 3) { f.unsafeMode = true; event = f.initialization(); }
            assertEquals("STOPPED", f.handler().handleRequest(event, null).get("status")); assertEquals(0, f.creates); assertTrue(f.writes.isEmpty());
        }
    }
    @Test void configurationAndRequestInjectionNeverReachesSecretsOrDatabase() {
        for (var change : List.of(Map.entry("DB_HOST", "other.example.com"), Map.entry("DB_NAME", "tlq"),
                Map.entry("AWS_LAMBDA_FUNCTION_NAME", "tcss562-sync-init"), Map.entry("MASTER_SECRET_ARN", "other"),
                Map.entry("INITIALIZATION_ID", LEAK), Map.entry("DB_SSL_MODE", "REQUIRED"))) {
            var f = new Fixture(); var e = env(); e.put(change.getKey(), change.getValue());
            var result = f.handler(e).handleRequest(Map.of("operation", "inspect"), null);
            assertEquals("STOPPED", result.get("status")); assertEquals(0, f.opens); assertTrue(f.secretReads.isEmpty()); assertFalse(result.toString().contains(LEAK));
        }
        var f = new Fixture(); assertEquals("STOPPED", f.handler().handleRequest(Map.of("operation", "inspect", "sql", LEAK), null).get("status")); assertTrue(f.secretReads.isEmpty());
    }
    @Test void certificateFailureAndMissingTlsEvidenceStopAndNeverExposeExceptionText() {
        for (boolean connectionFailure : List.of(true, false)) {
            var f = new Fixture(); f.tlsFailure = connectionFailure; f.tlsMissing = !connectionFailure;
            var result = f.handler().handleRequest(Map.of("operation", "inspect"), null);
            assertEquals("STOPPED", result.get("status")); assertFalse(result.toString().contains(LEAK)); assertTrue(f.writes.isEmpty());
        }
    }
    @Test void verificationIsReadOnlyUsesOnlyOwnedAppSecretsAndRejectsExtraPrivilegeNonemptyOrWrongOwner() {
        var f = new Fixture(); assertEquals("INITIALIZED", f.handler().handleRequest(f.initialization(), null).get("status"));
        f.writes.clear(); f.secretReads.clear();
        assertEquals("VERIFIED", f.handler().handleRequest(Map.of("operation", "verify"), null).get("status"));
        assertTrue(f.secretReads.stream().noneMatch(RdsAdminOnceHandler.MASTER::equals)); assertTrue(f.writes.isEmpty());
        f.extraPrivilege = true; assertEquals("STOPPED", f.handler().handleRequest(Map.of("operation", "verify"), null).get("status"));
        f.extraPrivilege = false; f.nonempty = true; assertEquals("STOPPED", f.handler().handleRequest(Map.of("operation", "verify"), null).get("status"));
        f.nonempty = false; f.owners.put(RdsAdminOnceHandler.name("load"), "other");
        assertEquals("STOPPED", f.handler().handleRequest(Map.of("operation", "verify"), null).get("status")); assertTrue(f.writes.isEmpty());
    }
    @Test void persistedSecretMismatchWarningOrUnexpectedIndexNeverReportsSuccess() {
        for (int mode = 0; mode < 3; mode++) {
            var f = new Fixture(); var event = f.initialization();
            if (mode == 0) f.staleSecret = true;
            if (mode == 1) f.warning = true;
            if (mode == 2) f.extraIndex = true;
            assertEquals("STOPPED", f.handler().handleRequest(event, null).get("status"));
            if (mode == 0) { assertTrue(f.accounts.isEmpty()); assertTrue(f.writes.isEmpty()); }
        }
    }
    @Test void generatedPasswordsHaveNoSqlQuotesOrBackslashesAndAreDistinct() {
        String a = RdsAdminOnceHandler.password(), b = RdsAdminOnceHandler.password();
        assertTrue(a.matches("Aa7![a-f0-9]{72}")); assertNotEquals(a, b);
    }
    @Test void showGrantsRejectsRoutineOrUnexpectedGrantEvenWhenTablePrivilegeViewMatches() {
        var f = new Fixture(); assertEquals("INITIALIZED", f.handler().handleRequest(f.initialization(), null).get("status"));
        f.routineGrant = true;
        assertEquals("STOPPED", f.handler().handleRequest(Map.of("operation", "verify"), null).get("status"));
        assertTrue(f.reads.stream().noneMatch(q -> q.contains("ROUTINE_PRIVILEGES")));
    }
    @Test void wrongEffectiveAccountOrMissingSslAccountRequirementStopsInitializationAcceptance() {
        for (boolean wrongAccount : List.of(true, false)) {
            var f = new Fixture(); var event = f.initialization();
            f.wrongAppUser = wrongAccount; f.badSsl = !wrongAccount;
            var result = f.handler().handleRequest(event, null);
            assertEquals("STOPPED", result.get("status")); assertEquals(true, result.get("ddlMayHaveCommitted"));
            assertEquals(3, f.secrets.size()); assertFalse(result.toString().contains(PASSWORD));
        }
    }
}
