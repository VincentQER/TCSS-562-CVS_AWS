package edu.uw.tcss562.tlq;

import java.math.BigDecimal;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class RoundQueryServiceTest {
    @Test void allThreeQueriesUseTeammateExpressionWithoutRunFilter() {
        for (var group : RoundQueryService.Group.values()) {
            String sql = RoundQueryService.sql(group).replaceAll("\\s+", " ");
            assertTrue(sql.contains("FROM payments_raw"));
            assertFalse(sql.contains("run_id"));
            assertTrue(sql.contains("TRIM("));
            assertTrue(sql.contains("REGEXP '^-?[0-9]+(\\\\.[0-9]+)?$'"));
            assertTrue(sql.contains("DECIMAL(30, 2)"));
            assertTrue(sql.contains("ELSE 0 END AS amount"));
            assertFalse(sql.contains("invalid_count"));
            assertTrue(sql.contains("COUNT(*) AS record_count"));
            assertTrue(sql.contains("COALESCE(SUM(amount), 0) AS total_amount"));
            assertFalse(sql.contains("AVG("));
            if (group.column != null) assertTrue(sql.contains("GROUP BY " + group.column + " ORDER BY " + group.column));
        }
    }

    static JdbcQueryServiceTest.FakeJdbc database(long invalid, String sum) {
        var db = new JdbcQueryServiceTest.FakeJdbc();
        var row = JdbcQueryServiceTest.aggregate(2, 1, sum, "1", invalid);
        row.put("record_count", 2L);
        row.put("total_amount", sum == null ? null : new BigDecimal(sum));
        row.put("recipientState", "WA");
        row.put("teachingHospitalName", "Hospital");
        db.rows.add(row);
        return db;
    }

    @Test void readsAggregateLabelsWithoutReclassifyingInvalidAmounts() throws Exception {
        var db = database(2, "0.00");
        var result = new RoundQueryService(db).query(RoundQueryService.Group.HOSPITAL);
        assertTrue(db.readOnly);
        assertEquals(java.util.List.of(), db.parameters);
        assertEquals("Hospital", result.getFirst().get("teachingHospitalName"));
        assertEquals(2L, result.getFirst().get("record_count"));
        assertEquals("0.00", result.getFirst().get("total_amount"));
    }

    @Test void databaseErrorsRemainSafeWithoutRetry() {
        var db = database(0, "1"); db.fail = true;
        assertEquals(JdbcQueryService.Error.DATABASE_ERROR, assertThrows(JdbcQueryService.QueryFailure.class,
            () -> new RoundQueryService(db).query(RoundQueryService.Group.STATE)).error());
    }
}
