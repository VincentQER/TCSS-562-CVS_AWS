package edu.uw.tcss562.tlq;

import java.util.Map;
import java.util.Set;

/** Explicit opt-in RDS target. Existing Aurora/local configuration stays compatible. */
final class RoundTarget {
    static final String RDS_PROFILE = "rds-mysql-v1";
    static final String RDS_DATABASE = "tcss562_sync_rds_v1";
    static final String RDS_HOST_PATTERN = "tcss562-sync-rds-mysql\\.[a-z0-9-]+\\.us-east-2\\.rds\\.amazonaws\\.com";
    private RoundTarget() { }

    static boolean rds(Map<String, String> environment) {
        String profile = environment.getOrDefault("TLQ_DB_PROFILE", "aurora-v2");
        if (!Set.of("aurora-v2", RDS_PROFILE).contains(profile)) {
            throw new IllegalStateException("Unknown database profile");
        }
        return RDS_PROFILE.equals(profile);
    }

    static String database(Map<String, String> environment) {
        return rds(environment) ? RDS_DATABASE : RoundDatabase.CLOUD_DATABASE;
    }

    static String username(String role) {
        if (role == null || !Set.of("prepare", "load", "query").contains(role)) throw new IllegalStateException("Invalid RDS role");
        return "tlq_" + role + "_rds";
    }

    static void validate(Map<String, String> environment, String role) {
        username(role);
        String host = environment.getOrDefault("DB_HOST", "");
        String secret = environment.getOrDefault("DB_SECRET_ARN", "");
        if (!rds(environment) || !role.equals(environment.get("TLQ_DB_ROLE"))
                || !host.matches(RDS_HOST_PATTERN) || !host.equals(environment.get("TLQ_RDS_EXPECTED_HOST"))
                || !RDS_DATABASE.equals(environment.get("DB_NAME")) || !"payments_raw".equals(environment.get("DB_TABLE"))
                || !"3306".equals(environment.getOrDefault("DB_PORT", "3306"))
                || !"VERIFY_IDENTITY".equals(environment.getOrDefault("DB_SSL_MODE", "VERIFY_IDENTITY"))
                || !secret.matches("arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/"
                    + role + "-[A-Za-z0-9]{6}")
                || !"us-east-2".equals(environment.getOrDefault("DB_SECRET_REGION", "us-east-2"))
                || environment.containsKey("DB_USER") || environment.containsKey("DB_PASSWORD")
                || environment.containsKey("MASTER_SECRET_ARN")) {
            throw new IllegalStateException("RDS endpoint, schema, role, Secret or TLS profile mismatch");
        }
    }
}
