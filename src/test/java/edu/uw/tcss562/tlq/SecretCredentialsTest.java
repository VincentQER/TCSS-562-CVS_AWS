package edu.uw.tcss562.tlq;

import java.io.PrintWriter;
import java.io.StringWriter;
import java.sql.SQLException;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class SecretCredentialsTest {
    private static final String ARN = "arn:aws:secretsmanager:us-east-2:123456789012:secret:fixture-AbCdEf";
    private static final String JSON = "{\"username\":\"fixture-user\",\"password\":\"synthetic-sensitive-marker\",\"host\":\"ignored\"}";

    private Map<String, String> environment() {
        return new HashMap<>(Map.of("DB_HOST", "localhost", "DB_NAME", "fixture_db", "DB_TABLE", "payments",
            "DB_SECRET_ARN", ARN));
    }

    private void assertRedacted(Throwable exception) {
        var output = new StringWriter();
        exception.printStackTrace(new PrintWriter(output));
        assertTrue(!output.toString().contains("synthetic-sensitive-marker"), "Sensitive diagnostic leaked");
        assertNull(exception.getCause());
    }

    @Test void cachesUntilExpiryAndExplicitInvalidation() {
        var calls = new AtomicInteger();
        var time = new AtomicLong();
        var source = new SecretCredentials(ARN, "us-east-2", 5, (arn, region) -> {
            assertEquals(ARN, arn); assertEquals("us-east-2", region);
            calls.incrementAndGet(); return JSON;
        }, time::get);
        var first = source.get();
        assertSame(first, source.get()); assertEquals(1, calls.get());
        assertEquals("fixture-user", first.username);
        assertTrue(first.password.equals("synthetic-sensitive-marker"), "Credential forwarding mismatch");
        assertEquals("DatabaseCredentials[REDACTED]", first.toString());
        time.set(5_000_000_000L); source.get(); assertEquals(2, calls.get());
        source.invalidate(); source.get(); assertEquals(3, calls.get());
    }

    @Test void zeroTtlDisablesCache() {
        var calls = new AtomicInteger();
        var source = new SecretCredentials(ARN, "us-east-2", 0,
            (a, r) -> { calls.incrementAndGet(); return JSON; }, () -> 0);
        source.get(); source.get(); assertEquals(2, calls.get());
    }

    @Test void rejectsInvalidSecretWithoutLeakingParserDiagnostics() {
        for (String invalid : new String[] {null, "synthetic-sensitive-marker", "[]", "{}",
                "{\"username\":\"u\",\"password\":null}",
                "{\"username\":\"u\",\"password\":\"\"}", JSON + " {}",
                "{\"username\":\"u\",\"password\":\"synthetic-sensitive-marker\",\"password\":\"x\"}"}) {
            var source = new SecretCredentials(ARN, "us-east-2", 5, (a, r) -> invalid, () -> 0);
            assertRedacted(assertThrows(IllegalStateException.class, source::get));
        }
    }

    @Test void expiredCacheNeverMasksRetrievalFailureAndLaterCallCanRecover() {
        var calls = new AtomicInteger(); var time = new AtomicLong();
        var source = new SecretCredentials(ARN, "us-east-2", 1, (a, r) -> {
            if (calls.incrementAndGet() == 2) throw new IllegalStateException("synthetic-sensitive-marker");
            return JSON;
        }, time::get);
        source.get(); time.set(1_000_000_000L);
        assertRedacted(assertThrows(IllegalStateException.class, source::get));
        assertEquals(2, calls.get()); source.get(); assertEquals(3, calls.get());
    }

    @Test void validatesConfigurationBeforeRetrievalAndRejectsMixedModes() {
        for (var entry : Map.of("DB_SECRET_ARN", "bad", "DB_SECRET_REGION", "us-west-2",
                "DB_SECRET_CACHE_SECONDS", "3601", "DB_PASSWORD", "synthetic-sensitive-marker").entrySet()) {
            var env = environment(); env.put(entry.getKey(), entry.getValue());
            assertRedacted(assertThrows(IllegalStateException.class, () -> MysqlConnectionFactory.fromEnvironment(env,
                (a, r) -> { fail("Unexpected secret read"); return null; }, () -> 0,
                (u, p) -> { fail("Unexpected database connection"); return null; })));
        }
    }

    @Test void connectionFailureInvalidatesCacheWithoutRetryingConnection() {
        var reads = new AtomicInteger(); var connections = new AtomicInteger();
        var factory = MysqlConnectionFactory.fromEnvironment(environment(),
            (a, r) -> { reads.incrementAndGet(); return JSON; }, () -> 0, (url, properties) -> {
                connections.incrementAndGet();
                assertTrue(properties.getProperty("password").equals("synthetic-sensitive-marker"), "Password mismatch");
                assertEquals("false", properties.getProperty("autoReconnect"));
                throw new SQLException("synthetic-sensitive-marker", "28000", 1045);
            });
        assertEquals(0, reads.get());
        var error = assertThrows(SQLException.class, factory::open); assertRedacted(error);
        assertEquals("28000", error.getSQLState()); assertEquals(1045, error.getErrorCode());
        assertEquals(1, reads.get()); assertEquals(1, connections.get());
        assertRedacted(assertThrows(SQLException.class, factory::open));
        assertEquals(2, reads.get()); assertEquals(2, connections.get());
    }

    @Test void retrievalFailureNeverConnectsAndNeverFallsBackToLocalPassword() {
        var calls = new AtomicInteger();
        var factory = MysqlConnectionFactory.fromEnvironment(environment(), (a, r) -> {
            calls.incrementAndGet(); throw new IllegalStateException("synthetic-sensitive-marker");
        }, () -> 0, (u, p) -> { fail("Must not connect"); return null; });
        assertRedacted(assertThrows(SQLException.class, factory::open)); assertEquals(1, calls.get());
    }

    @Test void successfulConnectionsReuseSecretAndRefreshAfterRotationTtl() throws Exception {
        var reads = new AtomicInteger(); var connections = new AtomicInteger(); var time = new AtomicLong();
        var env = environment(); env.put("DB_SECRET_CACHE_SECONDS", "1");
        var factory = MysqlConnectionFactory.fromEnvironment(env, (a, r) -> {
            reads.incrementAndGet(); return JSON;
        }, time::get, (url, properties) -> {
            connections.incrementAndGet();
            assertTrue(properties.getProperty("password").equals("synthetic-sensitive-marker"), "Password mismatch");
            return validConnection();
        });
        try (var first = factory.open(); var second = factory.open()) {
            assertEquals(1, reads.get()); assertEquals(2, connections.get());
        }
        time.set(1_000_000_000L);
        try (var third = factory.open()) { assertEquals(2, reads.get()); assertEquals(3, connections.get()); }
    }

    @SuppressWarnings("unchecked")
    private static <T> T proxy(Class<T> type, java.lang.reflect.InvocationHandler handler) {
        return (T) java.lang.reflect.Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[] {type}, handler);
    }

    private static java.sql.Connection validConnection() {
        return proxy(java.sql.Connection.class, (p, m, a) -> switch (m.getName()) {
            case "close" -> null;
            case "getCatalog" -> "fixture_db";
            case "getMetaData" -> proxy(java.sql.DatabaseMetaData.class, (mp, mm, ma) -> {
                if (!mm.getName().equals("getColumns")) throw new UnsupportedOperationException();
                var fields = new java.util.ArrayList<String>(); fields.add("run_id"); fields.addAll(PaymentSchema.JSON_FIELDS);
                var index = new AtomicInteger(-1);
                return proxy(java.sql.ResultSet.class, (rp, rm, ra) -> switch (rm.getName()) {
                    case "next" -> index.incrementAndGet() < fields.size();
                    case "getInt" -> java.sql.Types.LONGVARCHAR;
                    case "getString" -> "TABLE_NAME".equals(ra[0]) ? "payments" : fields.get(index.get());
                    case "close" -> null;
                    default -> throw new UnsupportedOperationException();
                });
            });
            case "prepareStatement" -> proxy(java.sql.PreparedStatement.class, (sp, sm, sa) -> switch (sm.getName()) {
                case "setString", "close" -> null;
                case "executeQuery" -> {
                    var index = new AtomicInteger();
                    yield proxy(java.sql.ResultSet.class, (rp, rm, ra) -> switch (rm.getName()) {
                        case "next" -> index.incrementAndGet() == 1;
                        case "getString" -> "InnoDB";
                        case "close" -> null;
                        default -> throw new UnsupportedOperationException();
                    });
                }
                default -> throw new UnsupportedOperationException();
            });
            default -> throw new UnsupportedOperationException();
        });
    }
}
