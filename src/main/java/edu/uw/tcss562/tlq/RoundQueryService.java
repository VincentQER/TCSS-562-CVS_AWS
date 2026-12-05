package edu.uw.tcss562.tlq;

import java.sql.SQLException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** The three teammate payment_aggregates.sql queries, including amount conversion and labels. */
public final class RoundQueryService {
    public enum Group {
        OVERALL(null), STATE("recipientState"), HOSPITAL("teachingHospitalName");
        final String column;
        Group(String column) { this.column = column; }
    }
    private final JdbcLoadService.ConnectionFactory connections;
    public RoundQueryService(JdbcLoadService.ConnectionFactory connections) { this.connections = connections; }

    static String sql(Group group) {
        try { return RoundDatabase.statements().get(2 + group.ordinal()); }
        catch (java.io.IOException failure) { throw new IllegalStateException("Aggregate SQL resource unavailable"); }
    }

    public List<Map<String, Object>> query(Group group) throws JdbcQueryService.QueryFailure {
        try (var connection = connections.open()) {
            connection.setReadOnly(true);
            try (var statement = connection.prepareStatement(sql(group))) {
                List<Map<String, Object>> rows = new ArrayList<>();
                try (var result = statement.executeQuery()) {
                    while (result.next()) {
                        Map<String, Object> row = new LinkedHashMap<>();
                        if (group.column != null) row.put(group.column, result.getString(group.column));
                        row.put("record_count", result.getLong("record_count"));
                        row.put("total_amount", result.getBigDecimal("total_amount").toPlainString());
                        rows.add(row);
                    }
                }
                return rows;
            }
        } catch (SQLException exception) {
            throw new JdbcQueryService.QueryFailure(JdbcQueryService.Error.DATABASE_ERROR,
                exception.getSQLState(), exception.getErrorCode());
        }
    }
}
