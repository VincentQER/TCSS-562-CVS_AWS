package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.JsonNode;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Pattern;

/** Independent CSV arithmetic for the validation inputs; never calls JDBC, SQL, or QueryRules. */
final class CsvAggregateReference {
    private static final Pattern NUMBER = Pattern.compile("\\A-?[0-9]+(?:\\.[0-9]+)?\\z");
    private static final class Aggregate {
        long count;
        BigDecimal sum = new BigDecimal("0.00");
    }

    static BigDecimal amount(String raw) {
        if (raw == null) return new BigDecimal("0.00");
        int start = 0, end = raw.length();
        while (start < end && raw.charAt(start) == ' ') start++;
        while (end > start && raw.charAt(end - 1) == ' ') end--;
        String trimmed = raw.substring(start, end);
        if (!NUMBER.matcher(trimmed).matches()) return new BigDecimal("0.00");
        BigDecimal value = new BigDecimal(trimmed).setScale(2, RoundingMode.HALF_UP);
        // Do not guess MySQL's overflow or unusual regex/SQL-mode behavior in a reference oracle.
        require(value.precision() <= 30);
        return value;
    }

    static List<Map<String, Object>> aggregate(List<Map<String, String>> records, RoundQueryService.Group group) {
        Map<String, Aggregate> groups = new LinkedHashMap<>();
        if (group == RoundQueryService.Group.OVERALL) groups.put("", new Aggregate());
        for (var row : records) {
            String key = group.column == null ? "" : row.get(group.column);
            var current = groups.computeIfAbsent(key, ignored -> new Aggregate());
            current.count++;
            current.sum = current.sum.add(amount(row.get("totalAmountOfPaymentUsdollars")));
        }
        List<Map<String, Object>> result = new ArrayList<>();
        for (var entry : groups.entrySet()) {
            Map<String, Object> row = new LinkedHashMap<>();
            if (group.column != null) row.put(group.column, entry.getKey());
            row.put("record_count", entry.getValue().count);
            row.put("total_amount", entry.getValue().sum.toPlainString());
            result.add(row);
        }
        return result;
    }

    /** Compare complete label sets, not result order or an SQL-derived grouping reference. */
    static void verify(List<Map<String, Object>> expected, JsonNode actual, RoundQueryService.Group group) {
        require(actual.isArray() && actual.size() == expected.size());
        Map<String, Map<String, Object>> byLabel = new LinkedHashMap<>();
        for (var row : expected) byLabel.put(group.column == null ? "" : (String) row.get(group.column), row);
        for (var row : actual) {
            require(row.isObject() && row.size() == (group.column == null ? 2 : 3));
            String label = "";
            if (group.column != null) {
                require(row.has(group.column) && (row.get(group.column).isTextual() || row.get(group.column).isNull()));
                label = row.get(group.column).isNull() ? null : row.get(group.column).asText();
            }
            var reference = byLabel.remove(label);
            require(reference != null && row.path("record_count").isIntegralNumber());
            require(row.path("record_count").asLong() == ((Number) reference.get("record_count")).longValue());
            require(row.path("total_amount").isTextual());
            require(new BigDecimal(row.path("total_amount").asText()).compareTo(new BigDecimal((String) reference.get("total_amount"))) == 0);
        }
        require(byLabel.isEmpty());
    }

    private static void require(boolean condition) {
        if (!condition) throw new IllegalStateException("Independent CSV aggregate reference mismatch or unsupported overflow");
    }
}
