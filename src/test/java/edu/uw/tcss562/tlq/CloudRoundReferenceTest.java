package edu.uw.tcss562.tlq;

import static org.junit.jupiter.api.Assertions.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.lang.reflect.Proxy;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

final class CloudRoundReferenceTest {
    private static final ObjectMapper JSON = new ObjectMapper();

    @Test void temporaryDdlChangesOnlyTheCreationScope() throws Exception {
        String actual = CloudRoundReferenceMain.temporaryDdl();
        assertEquals(RoundDatabase.statements().get(1), actual.replace("CREATE TEMPORARY TABLE payments_raw", "CREATE TABLE IF NOT EXISTS payments_raw"));
        assertFalse(actual.contains("DROP"));
        assertTrue(actual.startsWith("CREATE TEMPORARY TABLE payments_raw"));
    }

    @Test void databaseWeightsReceiveOriginalLabelsAndControlEquivalence() throws Exception {
        var connection = weights(Map.of("Mount Sinai Hospital", "DATABASE_WEIGHT", "MOUNT SINAI HOSPITAL", "DATABASE_WEIGHT"));
        var expected = Map.of("TEXT:DATABASE_WEIGHT", row(99998, "15186617.30"));
        var actual = JSON.readTree("[{\"teachingHospitalName\":\"MOUNT SINAI HOSPITAL\",\"record_count\":99998,\"total_amount\":\"15186617.300\"}]");
        CloudRoundReferenceMain.compare(connection, RoundQueryService.Group.HOSPITAL, expected, actual);
        assertEquals("TEXT:DATABASE_WEIGHT", CloudRoundReferenceMain.weight(connection, "Mount Sinai Hospital"));
    }

    @Test void nullAndEmptyRemainDifferentDatabaseGroups() throws Exception {
        var connection = weights(Map.of("", ""));
        assertNotEquals(CloudRoundReferenceMain.weight(connection, null), CloudRoundReferenceMain.weight(connection, ""));
        var expected = Map.of("NULL", row(1, "1.00"), "TEXT:", row(99997, "2.00"));
        var actual = JSON.readTree("[{\"recipientState\":\"\",\"record_count\":99997,\"total_amount\":\"2.00\"},{\"recipientState\":null,\"record_count\":1,\"total_amount\":\"1.00\"}]");
        CloudRoundReferenceMain.compare(connection, RoundQueryService.Group.STATE, expected, actual);
    }

    @Test void duplicateEquivalentGroupsAndWrongAmountsAreRejected() throws Exception {
        var connection = weights(Map.of("A", "ONE", "a", "ONE", "B", "TWO"));
        var expected = Map.of("TEXT:ONE", row(49999, "1.00"), "TEXT:TWO", row(49999, "2.00"));
        var duplicate = JSON.readTree("[{\"recipientState\":\"A\",\"record_count\":49999,\"total_amount\":\"1.00\"},{\"recipientState\":\"a\",\"record_count\":49999,\"total_amount\":\"2.00\"}]");
        assertThrows(IllegalStateException.class, () -> CloudRoundReferenceMain.compare(connection, RoundQueryService.Group.STATE, expected, duplicate));
        var wrong = JSON.readTree("[{\"recipientState\":\"A\",\"record_count\":49999,\"total_amount\":\"1.00\"},{\"recipientState\":\"B\",\"record_count\":49999,\"total_amount\":\"3.00\"}]");
        assertThrows(IllegalStateException.class, () -> CloudRoundReferenceMain.compare(connection, RoundQueryService.Group.STATE, expected, wrong));
    }

    @Test void unknownMissingAndExtraLabelsAreRejected() throws Exception {
        var connection = weights(Map.of("A", "ONE", "B", "TWO"));
        var expected = Map.of("TEXT:ONE", row(99998, "1.00"));
        var unknown = JSON.readTree("[{\"recipientState\":\"B\",\"record_count\":99998,\"total_amount\":\"1.00\"}]");
        assertThrows(IllegalStateException.class, () -> CloudRoundReferenceMain.compare(connection, RoundQueryService.Group.STATE, expected, unknown));
        assertThrows(IllegalStateException.class, () -> CloudRoundReferenceMain.compare(connection, RoundQueryService.Group.STATE, expected, JSON.readTree("[]")));
    }

    private static Map<String, Object> row(long count, String amount) {
        return Map.of("record_count", count, "total_amount", amount);
    }

    @Test void diagnosticsClassifySqlFailuresWithoutReturningRawMessages() {
        for (var sample : List.of(
                Map.entry(1045, "AUTHENTICATION_REJECTED"),
                Map.entry(1044, "DATABASE_ACCESS_DENIED"),
                Map.entry(1049, "REFERENCE_DATABASE_NOT_FOUND"),
                Map.entry(1130, "CLIENT_HOST_NOT_ALLOWED"),
                Map.entry(1142, "TEMPORARY_TABLE_PRIVILEGE_DENIED"))) {
            var error = new java.sql.SQLException("synthetic-password jdbc:mysql://sensitive-connection", "42000", sample.getKey());
            var safe = CloudRoundReferenceMain.safeFailure(error, "CREATE_SESSION_TEMPORARY_TABLE");
            assertEquals(sample.getValue(), safe.get("errorCategory"));
            assertEquals(sample.getKey(), safe.get("databaseErrorCode"));
            assertEquals("42000", safe.get("sqlState"));
            assertFalse(safe.toString().contains("synthetic-password"));
            assertFalse(safe.toString().contains("jdbc:"));
        }
    }

    @Test void diagnosticsSeparateConsolePropertiesConnectionAndTlsFailures() {
        assertEquals("INTERACTIVE_CONSOLE_UNAVAILABLE", CloudRoundReferenceMain.safeFailure(new IllegalStateException(), "SECURE_CONSOLE").get("errorCategory"));
        assertEquals("REFERENCE_PROPERTIES_MISMATCH", CloudRoundReferenceMain.safeFailure(new IllegalStateException(), "CHECK_REFERENCE_PROPERTIES").get("errorCategory"));
        var connection = new java.sql.SQLException("synthetic-sensitive", "08S01", 0);
        assertEquals("DATABASE_CONNECTION_FAILURE", CloudRoundReferenceMain.safeFailure(connection, "CONNECT_LOCAL_REFERENCE").get("errorCategory"));
        connection.initCause(new javax.net.ssl.SSLException("synthetic-sensitive"));
        assertEquals("TLS_HANDSHAKE_FAILURE", CloudRoundReferenceMain.safeFailure(connection, "CONNECT_LOCAL_REFERENCE").get("errorCategory"));
    }

    @Test void framedPasswordPreservesWhitespaceUnicodeAndLineBreaksExactly() throws Exception {
        char[] expected = "  synthetic-密碼-🙂\r\n\t  ".toCharArray();
        byte[] encoded = new String(expected).getBytes(java.nio.charset.StandardCharsets.UTF_8);
        var bytes = new java.io.ByteArrayOutputStream();
        var data = new java.io.DataOutputStream(bytes);
        data.writeInt(encoded.length);
        data.write(encoded);
        char[] actual = CloudRoundReferenceMain.readFramedPassword(new java.io.ByteArrayInputStream(bytes.toByteArray()));
        assertArrayEquals(expected, actual);
        java.util.Arrays.fill(actual, '\0');
    }

    @Test void framedPasswordRejectsIncompleteAndMalformedInput() throws Exception {
        assertThrows(java.io.EOFException.class, () -> CloudRoundReferenceMain.readFramedPassword(new java.io.ByteArrayInputStream(new byte[]{0, 0, 0, 2, 65})));
        assertThrows(java.nio.charset.CharacterCodingException.class, () -> CloudRoundReferenceMain.readFramedPassword(new java.io.ByteArrayInputStream(new byte[]{0, 0, 0, 1, (byte) 0xff})));
    }

    private static Connection weights(Map<String, String> weights) {
        return (Connection) Proxy.newProxyInstance(Connection.class.getClassLoader(), new Class<?>[]{Connection.class}, (object, method, args) -> {
            if (method.getName().equals("prepareStatement")) {
                String sql = (String) args[0];
                assertTrue(sql.contains("WEIGHT_STRING") && sql.contains("COLLATE utf8mb4_0900_ai_ci"));
                String[] value = {null};
                return Proxy.newProxyInstance(PreparedStatement.class.getClassLoader(), new Class<?>[]{PreparedStatement.class}, (o, m, a) -> {
                    if (m.getName().equals("setString")) { value[0] = (String) a[1]; return null; }
                    if (m.getName().equals("executeQuery")) {
                        assertTrue(weights.containsKey(value[0]), "The exact original label must be passed to SQL");
                        return Proxy.newProxyInstance(ResultSet.class.getClassLoader(), new Class<?>[]{ResultSet.class}, (r, rm, ra) -> {
                            if (rm.getName().equals("next")) return true;
                            if (rm.getName().equals("getString")) return weights.get(value[0]);
                            if (rm.getName().equals("close")) return null;
                            throw new UnsupportedOperationException(rm.getName());
                        });
                    }
                    if (m.getName().equals("close")) return null;
                    throw new UnsupportedOperationException(m.getName());
                });
            }
            throw new UnsupportedOperationException(method.getName());
        });
    }
}
