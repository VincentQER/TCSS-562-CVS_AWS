package edu.uw.tcss562.tlq;

import java.lang.reflect.Proxy;
import java.sql.Connection;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** Offline initializer tests, not Aurora DDL validation. */
class AuroraInitHandlerTest {
    private final Map<String, Object> request = Map.of("operation", "initialize", "acknowledgeDdlAutoCommit", true);
    private Map<String, String> environment() {
        String prefix = "arn:aws:secretsmanager:us-east-2:123456789012:secret:";
        return Map.of("DB_HOST", "fixture.local", "DB_NAME", "tcss562_sync", "DB_TABLE", "payments_raw",
            "MASTER_SECRET_ARN", prefix + "rds!cluster-fixture", "LOAD_SECRET_ARN", prefix + "load-fixture",
            "QUERY_SECRET_ARN", prefix + "query-fixture");
    }

    private String read(String arn, String region) {
        String user = arn.contains("rds!") ? "tlq_admin" : arn.contains("load") ? "tlq_load" : "tlq_query";
        return "{\"username\":\"" + user + "\",\"password\":\"synthetic-init-marker\"}";
    }

    @Test void requiresExplicitDdlAcknowledgementWithoutReadingSecrets() {
        var handler = new AuroraInitHandler(environment(), (a, r) -> { fail("Unexpected read"); return null; },
            (u, p) -> { fail("Unexpected connection"); return null; });
        assertEquals("REJECTED", handler.handleRequest(Map.of("operation", "initialize"), null).get("status"));
    }

    @Test void secretErrorsAreFixedAndNeverConnect() {
        var handler = new AuroraInitHandler(environment(), (a, r) -> { throw new IllegalStateException("synthetic-init-marker"); },
            (u, p) -> { fail("Unexpected connection"); return null; });
        var result = handler.handleRequest(request, null);
        assertEquals("READ_CREDENTIALS", result.get("stage"));
        assertEquals(false, result.get("ddlMayHaveCommitted"));
        assertTrue(!result.toString().contains("synthetic-init-marker"), "Sensitive diagnostic leaked");
    }

    @Test void existingSchemaStopsBeforeAnyDdl() {
        var jdbc = new FakeJdbc(); jdbc.existing = true;
        var result = handler(jdbc).handleRequest(request, null);
        assertEquals("STOP_EXISTING_OBJECT", result.get("status"));
        assertEquals(0, jdbc.ddl.size());
    }

    @Test void initializesSchemaAndSeparateUsersWithoutInterpolatingPassword() {
        var jdbc = new FakeJdbc(); var result = handler(jdbc).handleRequest(request, null);
        assertEquals("INITIALIZED", result.get("status"));
        assertEquals(6, jdbc.ddl.size());
        assertTrue(jdbc.ddl.get(0).contains("CREATE DATABASE `tcss562_sync`"));
        assertTrue(jdbc.ddl.get(1).contains("CREATE TABLE `tcss562_sync`.`payments_raw`"));
        assertEquals(2, jdbc.boundPasswords);
        assertTrue(jdbc.ddl.stream().noneMatch(s -> s.contains("synthetic-init-marker")), "Unbound password in SQL");
        assertEquals(false, result.get("retryable"));
    }

    @Test void partialDdlFailureStopsWithoutRetryOrClaimingRollback() {
        var jdbc = new FakeJdbc(); jdbc.failSecondDdl = true;
        var result = handler(jdbc).handleRequest(request, null);
        assertEquals("FAILED", result.get("status"));
        assertEquals("CREATE_SCHEMA", result.get("stage"));
        assertEquals(true, result.get("ddlMayHaveCommitted"));
        assertEquals(2, jdbc.ddl.size()); assertEquals(1, jdbc.opens);
        assertTrue(!result.toString().contains("synthetic-init-marker"), "Sensitive diagnostic leaked");
    }

    @Test void schemaContainsAllContractFieldsAndNoDeduplicationOrFailureFixture() throws Exception {
        try (var input = AuroraInitHandler.class.getResourceAsStream("/aurora/schema.sql")) {
            assertNotNull(input);
            String sql = new String(input.readAllBytes(), java.nio.charset.StandardCharsets.UTF_8);
            for (String field : PaymentSchema.JSON_FIELDS) assertTrue(sql.contains("`" + field + "` LONGTEXT NOT NULL"));
            assertFalse(sql.contains("UNIQUE")); assertFalse(sql.contains("payments_rollback"));
            assertFalse(sql.contains("IF NOT EXISTS")); assertFalse(sql.contains("DROP "));
        }
    }

    @Test void verificationUsesOnlyApplicationSecretsAndNeverExecutesDdl() {
        var jdbc = new FakeJdbc(); var reads = new ArrayList<String>();
        var handler = new AuroraInitHandler(environment(), (arn, region) -> {
            reads.add(arn); return read(arn, region);
        }, (url, properties) -> jdbc.connection());
        var result = handler.handleRequest(Map.of("operation", "verify"), null);
        assertEquals("VERIFIED", result.get("status"));
        assertEquals(false, result.get("ddlMayHaveCommitted"));
        assertEquals(0, jdbc.ddl.size()); assertEquals(2, reads.size());
        assertTrue(reads.stream().noneMatch(a -> a.contains("rds!")));
    }

    private AuroraInitHandler handler(FakeJdbc jdbc) {
        return new AuroraInitHandler(environment(), this::read, (u, p) -> {
            assertEquals("VERIFY_IDENTITY", p.getProperty("sslMode"));
            assertEquals("false", p.getProperty("autoReconnect"));
            jdbc.opens++; return jdbc.connection();
        });
    }

    @SuppressWarnings("unchecked")
    private static <T> T proxy(Class<T> type, java.lang.reflect.InvocationHandler handler) {
        return (T) Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] {type}, handler);
    }

    private static class FakeJdbc {
        boolean existing, failSecondDdl;
        int opens, boundPasswords;
        final List<String> ddl = new ArrayList<>();
        Connection connection() {
            return proxy(Connection.class, (p, m, a) -> switch (m.getName()) {
                case "close" -> null;
                case "getCatalog" -> "tcss562_sync";
                case "getMetaData" -> proxy(java.sql.DatabaseMetaData.class, (mp, mm, ma) -> {
                    if (!mm.getName().equals("getColumns")) throw new UnsupportedOperationException();
                    var fields = new ArrayList<String>(); fields.add("run_id"); fields.addAll(PaymentSchema.JSON_FIELDS);
                    var index = new AtomicInteger(-1);
                    return proxy(java.sql.ResultSet.class, (rp, rm, ra) -> switch (rm.getName()) {
                        case "next" -> index.incrementAndGet() < fields.size();
                        case "getInt" -> java.sql.Types.LONGVARCHAR;
                        case "getString" -> "TABLE_NAME".equals(ra[0]) ? "payments_raw" : fields.get(index.get());
                        case "close" -> null;
                        default -> throw new UnsupportedOperationException();
                    });
                });
                case "createStatement" -> proxy(java.sql.Statement.class, (sp, sm, sa) -> {
                    if (sm.getName().equals("close")) return null;
                    ddl.add((String) sa[0]);
                    if (failSecondDdl && ddl.size() == 2) throw new SQLException("synthetic-init-marker");
                    return true;
                });
                case "prepareStatement" -> {
                    String sql = (String) a[0];
                    yield proxy(java.sql.PreparedStatement.class, (sp, sm, sa) -> switch (sm.getName()) {
                        case "close" -> null;
                        case "setString" -> {
                            if (sql.startsWith("CREATE USER")) {
                                assertTrue(sa[1].equals("synthetic-init-marker"), "Incorrect password binding");
                                boundPasswords++;
                            }
                            yield null;
                        }
                        case "execute" -> { ddl.add(sql); yield true; }
                        case "executeQuery" -> {
                            var next = new AtomicInteger();
                            yield proxy(java.sql.ResultSet.class, (rp, rm, ra) -> switch (rm.getName()) {
                                case "next" -> next.incrementAndGet() == 1;
                                case "getInt" -> existing ? 1 : 0;
                                case "getString" -> "InnoDB";
                                case "close" -> null;
                                default -> throw new UnsupportedOperationException();
                            });
                        }
                        default -> throw new UnsupportedOperationException();
                    });
                }
                default -> throw new UnsupportedOperationException();
            });
        }
    }
}
