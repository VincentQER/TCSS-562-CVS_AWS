package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class LocalRoundVerifyTest {
    private final ObjectMapper json = new ObjectMapper();
    @Test void comparesEveryGroupCountAmountAndLabelAndAcceptsNumericScaleDifferences() throws Exception {
        var reference = List.<Map<String, Object>>of(
            Map.of("recipientState", "WA", "record_count", 1L, "total_amount", "1.00"),
            Map.of("recipientState", "WI", "record_count", 2L, "total_amount", "2.50"));
        var actual = json.readTree("[{\"recipientState\":\"WA\",\"record_count\":1,\"total_amount\":\"1\"},"
            + "{\"recipientState\":\"WI\",\"record_count\":2,\"total_amount\":\"2.50\"}]");
        assertDoesNotThrow(() -> LocalRoundVerifyMain.compareAllGroups(RoundQueryService.Group.STATE, reference, actual, 3));
        for (String field : List.of("recipientState", "record_count", "total_amount")) {
            var changed = actual.deepCopy();
            ((com.fasterxml.jackson.databind.node.ObjectNode) changed.get(1)).put(field, "wrong");
            assertThrows(RuntimeException.class, () -> LocalRoundVerifyMain.compareAllGroups(RoundQueryService.Group.STATE, reference, changed, 3));
        }
        assertThrows(RuntimeException.class, () -> LocalRoundVerifyMain.compareAllGroups(RoundQueryService.Group.STATE, reference, actual, 998));
        assertThrows(RuntimeException.class, () -> LocalRoundVerifyMain.compareAllGroups(RoundQueryService.Group.STATE, reference, json.createArrayNode(), 3));
    }

    @Test void localPreparationTargetCannotBeTheOldValidationOrProjectDatabase() {
        assertEquals("tcss562_round_it", RoundDatabase.DATABASE);
        var test = new RoundDatabaseTest();
        for (String old : List.of("tlq_load_it", "tcss562_sync")) {
            test.catalog = old;
            assertThrows(Exception.class, () -> new RoundDatabase(test::connection).prepare());
            assertTrue(test.writes.isEmpty());
        }
    }
}
