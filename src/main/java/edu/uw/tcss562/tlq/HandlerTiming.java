package edu.uw.tcss562.tlq;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.Supplier;

/** Optional HTTP timing metadata, never part of payment rows or database writes. */
final class HandlerTiming {
    private static final com.fasterxml.jackson.databind.ObjectMapper MAPPER = new com.fasterxml.jackson.databind.ObjectMapper();
    private HandlerTiming() { }

    static String header(Map<String, Object> event, String name) {
        if (event != null && event.get("headers") instanceof Map<?, ?> headers) {
            for (var item : headers.entrySet()) {
                if (name.equalsIgnoreCase(String.valueOf(item.getKey())) && item.getValue() instanceof String value) {
                    return value;
                }
            }
        }
        return null;
    }

    static Map<String, Object> measure(String stage, Map<String, Object> event, long entryEpochMs,
            long startNs, int responseBudget, Supplier<Map<String, Object>> action) {
        String run = header(event, "x-tlq-run-id");
        String batch = header(event, "x-tlq-batch-id");
        String t1 = header(event, "x-tlq-transform-completed-epoch-ms");
        Long completed = null;
        boolean invalid = batch != null && (!batch.matches("[A-Za-z0-9_-]{1,64}")
            || run == null || !run.matches("[A-Za-z0-9_-]{1,128}"));
        if (t1 != null) {
            try {
                if (!t1.matches("[0-9]{1,15}") || batch == null) throw new IllegalArgumentException();
                completed = Long.valueOf(t1);
            } catch (IllegalArgumentException failure) { invalid = true; }
        }
        Map<String, Object> response = invalid
            ? new LinkedHashMap<>(Map.of("statusCode", 400, "isBase64Encoded", false,
                "body", "{\"error\":\"INVALID_TIMING_METADATA\",\"retryable\":false}"))
            : action.get();
        Map<String, String> headers = new LinkedHashMap<>();
        if (response.get("headers") instanceof Map<?, ?> existing) {
            existing.forEach((key, value) -> headers.put(String.valueOf(key), String.valueOf(value)));
        }
        headers.putIfAbsent("content-type", "application/json; charset=utf-8");
        headers.put("x-tlq-timing-version", "1");
        headers.put("x-tlq-handler-entry-epoch-ms", Long.toString(entryEpochMs));
        if (!invalid && batch != null) {
            headers.put("x-tlq-run-id", run);
            headers.put("x-tlq-batch-id", batch);
        }
        if (!invalid && completed != null && "load".equals(stage)) {
            headers.put("x-tlq-transform-completed-epoch-ms", t1);
            // Signed difference: clock skew must remain visible, including negative values.
            headers.put("x-tlq-handoff-latency-ms", Long.toString(entryEpochMs - completed));
        }
        response.put("headers", headers);
        headers.put("x-tlq-handler-processing-ms", Double.toString((System.nanoTime() - startNs) / 1_000_000.0));
        if ("transform".equals(stage) && Integer.valueOf(200).equals(response.get("statusCode"))) {
            headers.put("x-tlq-transform-completed-epoch-ms", Long.toString(System.currentTimeMillis()));
        }
        if (responseBudget > 0 && Integer.valueOf(200).equals(response.get("statusCode"))) {
            try {
                if (MAPPER.writeValueAsBytes(response).length + 64 > responseBudget) {
                    headers.remove("x-tlq-transform-completed-epoch-ms");
                    response.put("statusCode", 413);
                    response.put("body", "{\"error\":\"RESPONSE_TOO_LARGE\"}");
                }
            } catch (java.io.IOException failure) { throw new IllegalStateException("Timing response serialization failed"); }
        }
        headers.put("x-tlq-handler-processing-ms", Double.toString((System.nanoTime() - startNs) / 1_000_000.0));
        // The 64-byte reserve covers final numeric header length changes.
        // Refresh T1 after the final envelope budget check, immediately before returning.
        if ("transform".equals(stage) && Integer.valueOf(200).equals(response.get("statusCode"))) {
            headers.put("x-tlq-transform-completed-epoch-ms", Long.toString(System.currentTimeMillis()));
        }
        return response;
    }
}
