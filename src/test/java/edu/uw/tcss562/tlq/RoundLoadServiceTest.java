package edu.uw.tcss562.tlq;

import java.util.List;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class RoundLoadServiceTest {
    @Test void appendsDuplicatesWithSourceAndRunWithoutAnyDdl() throws Exception {
        var db = new JdbcLoadServiceTest.FakeJdbc();
        var row = JdbcLoadServiceTest.row();
        assertEquals(2, new JdbcLoadService(db, "payments_raw", true).load("round1", "input.csv#batch-000001", List.of(row, row)));
        assertTrue(db.sql.startsWith("INSERT INTO `payments_raw` (`run_id`, `source_object_key`,"));
        assertEquals(77, db.parameters.size());
        assertEquals("round1", db.stored.getFirst().get(1));
        assertEquals("input.csv#batch-000001", db.stored.getFirst().get(2));
        for (int i = 0; i < 75; i++) assertEquals(row.get(PaymentSchema.JSON_FIELDS.get(i)), db.stored.getFirst().get(i + 3));
        assertEquals(db.stored.getFirst(), db.stored.getLast());
        assertEquals(1, db.commits);
        assertEquals(1, db.executions);
    }

    @Test void missingSourceRejectedBeforeConnectingAndUncertainCommitNeverRetried() {
        var db = new JdbcLoadServiceTest.FakeJdbc();
        var service = new JdbcLoadService(db, "payments_raw", true);
        assertThrows(IllegalArgumentException.class, () -> service.load("run", List.of(JdbcLoadServiceTest.row())));
        assertEquals(0, db.opens);
        db.failCommit = true;
        assertEquals(JdbcLoadService.Outcome.UNKNOWN, assertThrows(JdbcLoadService.LoadFailure.class,
            () -> service.load("run", "input.csv#batch-000001", List.of(JdbcLoadServiceTest.row()))).outcome());
        assertEquals(1, db.opens); assertEquals(1, db.executions); assertEquals(1, db.commits);
    }
}
