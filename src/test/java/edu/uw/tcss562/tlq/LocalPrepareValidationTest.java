package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.math.BigDecimal;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** Only the new local handler adapter and independent CSV reference; no database connection. */
class LocalPrepareValidationTest {
    private final ObjectMapper json = new ObjectMapper();

    @Test void realHandlerLocalAdapterAcknowledgesOnlyTheFixedIsolatedDatabase() throws Exception {
        var db = new RoundDatabaseTest();
        var handler = RoundPrepareUrlHandler.localValidation(() -> new RoundDatabase(db::connection).prepare());
        var response = handler.handleRequest(Map.of("requestContext", Map.of("http", Map.of("method", "POST")),
            "headers", Map.of("content-type", "application/json", "x-tlq-run-id", "run-local-prepare"),
            "body", "{\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":true}", "isBase64Encoded", false), null);
        assertEquals(200, response.get("statusCode"));
        assertEquals("tcss562_round_it", json.readTree((String) response.get("body")).path("database").asText());
        assertEquals(4, db.writes.size());
        assertTrue(db.writes.stream().allMatch(sql -> sql.contains("`tcss562_round_it`")));
        assertTrue(db.writes.stream().noneMatch(sql -> sql.contains("tcss562_sync")));
    }

    @Test void csvOracleRetainsDuplicatesCountsInvalidValuesAndRoundsWithoutUsingSqlRules() {
        Map<String, String> a = Map.of("recipientState", "WA", "teachingHospitalName", "", "totalAmountOfPaymentUsdollars", " 1.235 ");
        Map<String, String> b = Map.of("recipientState", "OR", "teachingHospitalName", "Hospital", "totalAmountOfPaymentUsdollars", "-1.235");
        Map<String, String> c = Map.of("recipientState", "WA", "teachingHospitalName", "", "totalAmountOfPaymentUsdollars", "bad");
        var rows = List.of(a, a, b, c);
        var overall = CsvAggregateReference.aggregate(rows, RoundQueryService.Group.OVERALL);
        assertEquals(4L, overall.getFirst().get("record_count"));
        assertEquals("1.24", overall.getFirst().get("total_amount"));
        assertEquals(2, CsvAggregateReference.aggregate(rows, RoundQueryService.Group.STATE).size());
        assertEquals(2, CsvAggregateReference.aggregate(rows, RoundQueryService.Group.HOSPITAL).size());
        assertEquals(new BigDecimal("0.00"), CsvAggregateReference.amount("\t1.00"));
        assertThrows(IllegalStateException.class, () -> CsvAggregateReference.amount("1".repeat(29)));
    }

    @Test void csvOracleChecksEveryLabelCountAndSumIndependentlyOfResultOrder() throws Exception {
        var reference = List.<Map<String, Object>>of(
            Map.of("recipientState", "WA", "record_count", 2L, "total_amount", "3.00"),
            Map.of("recipientState", "OR", "record_count", 1L, "total_amount", "1.00"));
        var actual = json.readTree("[{\"recipientState\":\"OR\",\"record_count\":1,\"total_amount\":\"1\"},"
            + "{\"recipientState\":\"WA\",\"record_count\":2,\"total_amount\":\"3.00\"}]");
        assertDoesNotThrow(() -> CsvAggregateReference.verify(reference, actual, RoundQueryService.Group.STATE));
        for (String key : List.of("recipientState", "record_count", "total_amount")) {
            var altered = actual.deepCopy();
            ((com.fasterxml.jackson.databind.node.ObjectNode) altered.get(1)).put(key, "wrong");
            assertThrows(RuntimeException.class, () -> CsvAggregateReference.verify(reference, altered, RoundQueryService.Group.STATE));
        }
    }
}
