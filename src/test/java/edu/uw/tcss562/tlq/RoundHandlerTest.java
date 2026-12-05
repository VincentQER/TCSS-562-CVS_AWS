package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class RoundHandlerTest {
    private final ObjectMapper json = new ObjectMapper();
    Map<String, Object> event(String body, Map<String, String> extra) {
        var headers = new LinkedHashMap<String, String>();
        headers.put("content-type", "application/json"); headers.put("x-tlq-run-id", "trace-only-run");
        headers.putAll(extra);
        return Map.of("requestContext", Map.of("http", Map.of("method", "POST")), "headers", headers,
            "body", body, "isBase64Encoded", false);
    }

    @Test void sourceHeaderPreservesUtf8AndMissingOrInvalidSourceNeverLoads() throws Exception {
        String source = "\u6587\u4ef6.csv#batch-000001";
        int[] calls = {0};
        var handler = new LoadUrlHandler((run, key, rows) -> {
            calls[0]++; assertEquals("trace-only-run", run); assertEquals(source, key); return rows.size();
        }, true);
        String body = json.writeValueAsString(List.of(JdbcLoadServiceTest.row()));
        assertEquals(200, handler.handleRequest(event(body, Map.of("x-tlq-source-object-key-base64",
            Base64.getEncoder().encodeToString(source.getBytes(StandardCharsets.UTF_8)))), null).get("statusCode"));
        assertEquals(400, handler.handleRequest(event(body, Map.of()), null).get("statusCode"));
        assertEquals(400, handler.handleRequest(event(body, Map.of("x-tlq-source-object-key-base64", "%%%")), null).get("statusCode"));
        assertEquals(1, calls[0]);
    }

    @Test void roundQueriesAcceptOnlyThreeAgreedRequestsAndPreserveTeammateLabels() throws Exception {
        int[] calls = {0};
        var handler = new QueryUrlHandler(request -> {
            calls[0]++;
            var row = new LinkedHashMap<String, Object>();
            row.put("record_count", 0L); row.put("total_amount", "0.00");
            if (!request.groupBy().isEmpty()) row.put(request.groupBy().getFirst().column, null);
            return List.of(row);
        }, true);
        for (String groups : List.of("[]", "[\"state\"]", "[\"hospital\"]")) {
            var response = handler.handleRequest(event("{\"metrics\":[\"count\",\"sum\"],\"groupBy\":" + groups + "}", Map.of()), null);
            assertEquals(200, response.get("statusCode"));
            var payload = json.readTree((String) response.get("body"));
            assertEquals("teammate-payment-aggregates-v1", payload.path("rulesVersion").asText());
            assertTrue(payload.path("results").get(0).has("record_count"));
            assertFalse(payload.path("results").get(0).has("amountCount"));
        }
        for (String body : List.of("{}", "{\"groupBy\":[\"year\"],\"metrics\":[\"count\",\"sum\"]}",
                "{\"groupBy\":[\"state\",\"hospital\"],\"metrics\":[\"count\",\"sum\"]}",
                "{\"filters\":{\"state\":\"WA\"},\"metrics\":[\"count\",\"sum\"]}")) {
            assertEquals(400, handler.handleRequest(event(body, Map.of()), null).get("statusCode"));
        }
        assertEquals(3, calls[0]);
    }
}
