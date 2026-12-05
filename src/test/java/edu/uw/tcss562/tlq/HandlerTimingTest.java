package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.atomic.AtomicBoolean;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class HandlerTimingTest {
    private Map<String, Object> event(Map<String, String> headers, String body) {
        return Map.of("headers", headers, "body", body, "isBase64Encoded", false,
            "requestContext", Map.of("http", Map.of("method", "POST")));
    }

    @Test void transformAndLoadCorrelateWithoutChangingPaymentBodies() throws Exception {
        String csv = String.join(",", PaymentSchema.HEADERS) + "\n"
            + String.join(",", Collections.nCopies(75, "")) + "\n";
        var headers = new LinkedHashMap<>(Map.of("content-type", "text/csv", "x-tlq-run-id", "run-test",
            "x-tlq-batch-id", "batch-000001"));
        var transformed = new TransformUrlHandler().handleRequest(event(headers, csv), null);
        assertEquals(200, transformed.get("statusCode"));
        var metadata = (Map<?, ?>) transformed.get("headers");
        long t1 = Long.parseLong(metadata.get("x-tlq-transform-completed-epoch-ms").toString());
        headers.put("content-type", "application/json");
        headers.put("x-tlq-transform-completed-epoch-ms", Long.toString(t1));
        var loaded = new LoadUrlHandler((run, rows) -> {
            assertEquals("run-test", run);
            assertEquals(75, rows.getFirst().size());
            return rows.size();
        }).handleRequest(event(headers, (String) transformed.get("body")), null);
        assertEquals(200, loaded.get("statusCode"));
        var timing = (Map<?, ?>) loaded.get("headers");
        long t2 = Long.parseLong(timing.get("x-tlq-handler-entry-epoch-ms").toString());
        assertEquals(t2 - t1, Long.parseLong(timing.get("x-tlq-handoff-latency-ms").toString()));
        assertEquals("batch-000001", timing.get("x-tlq-batch-id"));
        assertEquals(Map.of("committedRecords", 1), new ObjectMapper().readValue((String) loaded.get("body"), Map.class));
    }

    @Test void negativeLatencyIsPreservedAndInvalidMetadataNeverLoads() {
        var invoked = new AtomicBoolean();
        var event = event(Map.of("X-TLQ-Run-Id", "run-test", "X-TLQ-Batch-Id", "batch-000001",
            "X-TLQ-Transform-Completed-Epoch-Ms", "2000"), "[]");
        var response = HandlerTiming.measure("load", event, 1990, System.nanoTime(), 0,
            () -> new LinkedHashMap<>(Map.of("statusCode", 200)));
        assertEquals("-10", ((Map<?, ?>) response.get("headers")).get("x-tlq-handoff-latency-ms"));
        var handler = new LoadUrlHandler((run, rows) -> { invoked.set(true); return rows.size(); });
        var rejected = handler.handleRequest(event(Map.of("x-tlq-batch-id", "batch-000001",
            "x-tlq-transform-completed-epoch-ms", "not-an-integer"), "[]"), null);
        assertEquals(400, rejected.get("statusCode"));
        assertFalse(invoked.get());
    }

    @Test void failedQueryStillReturnsMonotonicProcessingDuration() {
        var response = new QueryUrlHandler(request -> List.of()).handleRequest(null, null);
        assertEquals(400, response.get("statusCode"));
        assertTrue(Double.parseDouble(((Map<?, ?>) response.get("headers")).get("x-tlq-handler-processing-ms").toString()) >= 0);
    }
}
