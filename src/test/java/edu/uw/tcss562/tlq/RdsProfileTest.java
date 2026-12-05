package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.lang.reflect.Proxy;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.Statement;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/** Only configuration/JDBC/Secret doubles. No real Prepare, database or AWS. */
class RdsProfileTest {
    static Map<String, String> environment(String role) {
        var env = new LinkedHashMap<String, String>();
        env.put("TLQ_DB_PROFILE", "rds-mysql-v1"); env.put("TLQ_DB_ROLE", role);
        env.put("DB_HOST", "tcss562-sync-rds-mysql.example.us-east-2.rds.amazonaws.com");
        env.put("TLQ_RDS_EXPECTED_HOST", env.get("DB_HOST"));
        env.put("DB_NAME", RoundTarget.RDS_DATABASE); env.put("DB_TABLE", "payments_raw");
        env.put("DB_SECRET_ARN", "arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/" + role + "-ABCDEF");
        env.put("DB_SECRET_REGION", "us-east-2"); env.put("DB_SSL_MODE", "VERIFY_IDENTITY");
        return env;
    }

    @Test void allRdsRolesValidateWithoutSecretsOrConnections() {
        for (String role : List.of("prepare", "load", "query")) {
            var factory = MysqlConnectionFactory.fromEnvironment(environment(role), (a, r) -> { fail("No Secret read"); return null; },
                System::nanoTime, (url, props) -> { fail("No connection"); return null; });
            assertTrue(factory.isProjectRoundTarget());
            factory.requireRoundRole(role);
            assertThrows(IllegalStateException.class, () -> factory.requireRoundRole("different"));
        }
        RoundPrepareUrlHandler.validateEnvironment(environment("prepare"));
    }

    @Test void mixedAuroraTargetOrUnsafeConfigurationFailsBeforeSecretRead() {
        var changes = Map.of("DB_NAME", "tcss562_sync_v2", "DB_HOST", "tcss562-sync-aurora.cluster-example.us-east-2.rds.amazonaws.com",
            "TLQ_RDS_EXPECTED_HOST", "different.example", "DB_SSL_MODE", "REQUIRED", "DB_PORT", "3307",
            "DB_SECRET_REGION", "us-west-2", "TLQ_DB_PROFILE", "typo", "DB_TABLE", "another_table");
        changes.forEach((key, value) -> {
            var env = environment("prepare"); env.put(key, value);
            assertThrows(IllegalStateException.class, () -> MysqlConnectionFactory.fromEnvironment(env,
                (a, r) -> { fail("No Secret read"); return null; }, System::nanoTime,
                (u, p) -> { fail("No connection"); return null; }));
        });
        var wrongSecret = environment("prepare"); wrongSecret.put("DB_SECRET_ARN", environment("load").get("DB_SECRET_ARN"));
        assertThrows(IllegalStateException.class, () -> RoundPrepareUrlHandler.validateEnvironment(wrongSecret));
        var plaintext = environment("prepare"); plaintext.put("DB_PASSWORD", "synthetic-only");
        assertThrows(IllegalStateException.class, () -> RoundPrepareUrlHandler.validateEnvironment(plaintext));
        var missing = environment("prepare"); missing.remove("TLQ_DB_ROLE");
        assertThrows(IllegalStateException.class, () -> RoundPrepareUrlHandler.validateEnvironment(missing));
    }

    Connection connection(String catalog, String user, String version) {
        return connection(catalog, user, version, "STRICT_TRANS_TABLES");
    }
    Connection connection(String catalog, String user, String version, String mode) {
        return (Connection) Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{Connection.class},
            (p, m, a) -> switch (m.getName()) {
                case "getCatalog" -> catalog;
                case "createStatement" -> Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{Statement.class},
                    (s, method, args) -> switch (method.getName()) {
                        case "executeQuery" -> {
                            assertEquals("SELECT CURRENT_USER(), VERSION(), @@SESSION.sql_mode", args[0]);
                            yield Proxy.newProxyInstance(getClass().getClassLoader(), new Class<?>[]{ResultSet.class},
                                (r, rm, ra) -> switch (rm.getName()) {
                                    case "next" -> true;
                                    case "getString" -> Integer.valueOf(1).equals(ra[0]) ? user : Integer.valueOf(2).equals(ra[0]) ? version : mode;
                                    case "close" -> null;
                                    default -> throw new UnsupportedOperationException(rm.getName());
                                });
                        }
                        case "close" -> null;
                        default -> throw new UnsupportedOperationException(method.getName());
                    });
                case "close" -> null;
                default -> throw new UnsupportedOperationException(m.getName());
            });
    }

    @Test void preparationVerifiesEffectiveCatalogAccountVersionWithoutTableDependency() throws Exception {
        var env = environment("prepare");
        var good = MysqlConnectionFactory.fromEnvironment(env, (a, r) -> "{\"username\":\"tlq_prepare_rds\",\"password\":\"synthetic\"}",
            System::nanoTime, (u, p) -> connection(RoundTarget.RDS_DATABASE, "tlq_prepare_rds@%", "8.4.11"));
        try (var connection = good.openForRoundPreparation()) { assertNotNull(connection); }
        for (String wrong : List.of("catalog", "account", "version")) {
            var bad = MysqlConnectionFactory.fromEnvironment(env, (a, r) -> "{\"username\":\"tlq_prepare_rds\",\"password\":\"synthetic\"}",
                System::nanoTime, (u, p) -> connection(wrong.equals("catalog") ? "tcss562_sync_v2" : RoundTarget.RDS_DATABASE,
                    wrong.equals("account") ? "administrator@%" : "tlq_prepare_rds@%", wrong.equals("version") ? "8.4.10" : "8.4.11"));
            assertThrows(java.sql.SQLException.class, bad::openForRoundPreparation);
        }
        var wrongMode = MysqlConnectionFactory.fromEnvironment(env, (a, r) -> "{\"username\":\"tlq_prepare_rds\",\"password\":\"synthetic\"}",
            System::nanoTime, (u, p) -> connection(RoundTarget.RDS_DATABASE, "tlq_prepare_rds@%", "8.4.11", "NO_BACKSLASH_ESCAPES"));
        assertThrows(java.sql.SQLException.class, wrongMode::openForRoundPreparation);
        var master = MysqlConnectionFactory.fromEnvironment(env, (a, r) -> "{\"username\":\"master\",\"password\":\"synthetic\"}",
            System::nanoTime, (u, p) -> { fail("Master must never connect"); return null; });
        assertThrows(java.sql.SQLException.class, master::openForRoundPreparation);
    }

    @Test void destructiveDdlIsLimitedToNewSchemaAndOldSchemaIsRejected() throws Exception {
        var db = new RoundDatabaseTest(); db.catalog = RoundTarget.RDS_DATABASE;
        RoundDatabase.rds(db::connection).prepare();
        assertEquals(4, db.writes.size());
        assertTrue(db.writes.stream().allMatch(sql -> sql.contains("`tcss562_sync_rds_v1`.")));
        for (String old : List.of("tcss562_sync_v2", "tcss562_sync", "tcss562_round_it")) {
            var bad = new RoundDatabaseTest(); bad.catalog = old;
            assertThrows(Exception.class, () -> RoundDatabase.rds(bad::connection).prepare());
            assertTrue(bad.writes.isEmpty());
        }
    }

    @Test void rdsAcknowledgementKeepsTheSameRequestAndBusinessContract() throws Exception {
        int[] calls = {0};
        var response = new RoundPrepareUrlHandler(() -> calls[0]++, RoundTarget.RDS_DATABASE).handleRequest(
            new CloudRoundUpgradeTest().event("{\"operation\":\"prepare\",\"acknowledgeDdlAutoCommit\":true}", false), null);
        assertEquals(200, response.get("statusCode")); assertEquals(1, calls[0]);
        var body = new ObjectMapper().readTree((String) response.get("body"));
        assertEquals(RoundTarget.RDS_DATABASE, body.path("database").asText());
        assertEquals("teammate-payment-aggregates-v1", body.path("rulesVersion").asText());
    }
}
