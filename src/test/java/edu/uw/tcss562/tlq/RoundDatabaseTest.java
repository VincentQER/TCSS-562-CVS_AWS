package edu.uw.tcss562.tlq;

import java.lang.reflect.Proxy;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.List;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** Records JDBC calls without executing SQL or connecting to a server. */
class RoundDatabaseTest {
    List<String> writes = new ArrayList<>();
    int failAt;
    String catalog = "tcss562_round_it";
    String engine = "InnoDB";
    Connection connection() {
        return (Connection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{Connection.class},
            (p, method, args) -> switch (method.getName()) {
                case "getCatalog" -> catalog;
                case "getWarnings", "clearWarnings", "close" -> null;
                case "createStatement" -> statement();
                default -> throw new UnsupportedOperationException(method.getName());
            });
    }
    Statement statement() {
        return (Statement) Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{Statement.class},
            (p, method, args) -> switch (method.getName()) {
                case "executeQuery" -> Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{ResultSet.class},
                    (r, m, a) -> switch (m.getName()) {
                        case "next" -> true;
                        case "getString" -> engine;
                        case "close" -> null;
                        default -> throw new UnsupportedOperationException(m.getName());
                    });
                case "executeUpdate" -> {
                    writes.add((String) args[0]);
                    if (writes.size() == failAt) throw new java.sql.SQLException("sensitive details");
                    yield 0;
                }
                case "getWarnings", "clearWarnings", "close" -> null;
                default -> throw new UnsupportedOperationException(method.getName());
            });
    }

    @Test void onlyDropsTwoQualifiedTablesThenCreatesTeammateSchema() throws Exception {
        new RoundDatabase(this::connection).prepare();
        assertEquals(4, writes.size());
        assertEquals("DROP TABLE IF EXISTS `tcss562_round_it`.`payments_raw`", writes.get(0));
        assertEquals("DROP TABLE IF EXISTS `tcss562_round_it`.`loaded_destination_objects`", writes.get(1));
        assertTrue(writes.get(2).startsWith("CREATE TABLE IF NOT EXISTS `tcss562_round_it`.loaded_destination_objects"));
        assertTrue(writes.get(3).startsWith("CREATE TABLE IF NOT EXISTS `tcss562_round_it`.payments_raw"));
        String ddl = writes.get(3);
        assertTrue(ddl.contains("recipientState VARCHAR(255)"));
        assertTrue(ddl.contains("totalAmountOfPaymentUsdollars VARCHAR(64)"));
        assertTrue(ddl.contains("programYear VARCHAR(32)"));
        assertTrue(ddl.contains("teachingHospitalName(255)"));
        assertTrue(ddl.contains("run_id VARCHAR(1024) NOT NULL"));
        assertFalse(ddl.contains("LONGTEXT"));
        assertTrue(writes.stream().noneMatch(s -> s.contains("DROP DATABASE") || s.contains("CREATE DATABASE")));
    }

    @Test void wrongDatabaseOrNonTransactionalDefaultPreventsAnyDrop() {
        catalog = "other_database";
        assertThrows(Exception.class, () -> new RoundDatabase(this::connection).prepare());
        assertTrue(writes.isEmpty());
        catalog = "tcss562_round_it"; engine = "MyISAM";
        assertThrows(Exception.class, () -> new RoundDatabase(this::connection).prepare());
        assertTrue(writes.isEmpty());
    }

    @Test void partialDdlFailureStopsWithoutRetryOrRecoveryWrites() {
        failAt = 2;
        assertThrows(Exception.class, () -> new RoundDatabase(this::connection).prepare());
        assertEquals(2, writes.size());
    }
}
