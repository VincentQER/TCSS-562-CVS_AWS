package edu.uw.tcss562.tlq;

import java.util.Arrays;
import java.util.Map;

/** Manual loopback HTTP adapter for the Bash round and real local MySQL. No AWS calls. */
public final class LocalRoundHttpMain {
    public static void main(String[] args) {
        if (args.length != 1 || !args[0].matches("[A-Za-z0-9_]+")) {
            System.err.println("Usage: LocalRoundHttpMain LOCAL_DB_USER");
            System.exit(2);
        }
        try {
            var console = System.console();
            if (console == null) throw new IllegalStateException("Secure console required");
            char[] password = console.readPassword("Local application MySQL password (hidden): ");
            if (password == null || password.length == 0) throw new IllegalStateException("Password cancelled");
            MysqlConnectionFactory factory;
            try {
                factory = MysqlConnectionFactory.fromEnvironment(Map.of("DB_HOST", "127.0.0.1", "DB_PORT", "3306",
                    "DB_NAME", "tcss562_round_it", "DB_TABLE", "payments_raw", "DB_USER", args[0],
                    "DB_PASSWORD", new String(password), "DB_SSL_MODE", "REQUIRED"));
            } finally { Arrays.fill(password, '\0'); }
            var loader = new JdbcLoadService(factory, "payments_raw", true);
            var query = new RoundQueryService(factory);
            try (var server = new LocalHandlerHttpAdapter(Map.of(
                "/transform", new TransformUrlHandler(),
                "/load", new LoadUrlHandler((run, source, rows) -> loader.load(run, source, rows), true),
                "/query", new QueryUrlHandler(request -> query.query(request.groupBy().isEmpty()
                    ? RoundQueryService.Group.OVERALL : request.groupBy().getFirst() == QueryRequest.Dimension.STATE
                    ? RoundQueryService.Group.STATE : RoundQueryService.Group.HOSPITAL), true)),
                run -> {
                    if (run == null || run.isBlank()) throw new IllegalArgumentException("Run tracing required");
                })) {
                System.out.println("Local round HTTP base URL: " + server.baseUrl());
                console.readLine("Keep this adapter running during the Bash round. Press Enter after the round to stop: ");
            }
        } catch (Exception failure) {
            System.err.println("Local round adapter stopped; database and credential details are not exposed");
            System.exit(1);
        }
    }
}
