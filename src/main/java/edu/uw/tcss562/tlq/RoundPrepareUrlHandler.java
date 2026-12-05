package edu.uw.tcss562.tlq;

import com.amazonaws.services.lambda.runtime.Context;
import com.amazonaws.services.lambda.runtime.RequestHandler;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.json.JsonMapper;
import java.nio.ByteBuffer;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.Map;

/** One explicit preparation request; never accepts SQL, identifiers, hosts, or credentials from the caller. */
public final class RoundPrepareUrlHandler implements RequestHandler<Map<String, Object>, Map<String, Object>> {
    @FunctionalInterface interface Preparer { void prepare() throws Exception; }
    private final Preparer preparer;
    private final String database;
    private final JsonMapper json = JsonMapper.builder().enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
        .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).build();

    public RoundPrepareUrlHandler() { this(defaultPreparer(), RoundTarget.database(System.getenv())); }
    RoundPrepareUrlHandler(Preparer preparer) { this(preparer, RoundDatabase.CLOUD_DATABASE); }
    RoundPrepareUrlHandler(Preparer preparer, String database) {
        this.preparer = preparer; this.database = database;
    }
    /** Package-private test adapter; the production constructor always targets cloud v2. */
    static RoundPrepareUrlHandler localValidation(Preparer preparer) {
        return new RoundPrepareUrlHandler(preparer, RoundDatabase.DATABASE);
    }

    private static Preparer defaultPreparer() {
        return () -> {
            var environment = System.getenv();
            validateEnvironment(environment);
            var factory = MysqlConnectionFactory.fromEnvironment(environment);
            var round = RoundTarget.rds(environment) ? RoundDatabase.rds(factory::openForRoundPreparation)
                : RoundDatabase.cloud(factory::openForRoundPreparation);
            round.prepare();
        };
    }

    static void validateEnvironment(Map<String, String> environment) {
        if (RoundTarget.rds(environment)) { RoundTarget.validate(environment, "prepare"); return; }
        String arn = environment.getOrDefault("DB_SECRET_ARN", "");
        if (!RoundDatabase.CLOUD_DATABASE.equals(environment.get("DB_NAME"))
                || !"payments_raw".equals(environment.get("DB_TABLE"))
                || !"VERIFY_IDENTITY".equals(environment.getOrDefault("DB_SSL_MODE", "VERIFY_IDENTITY"))
                || !arn.matches("arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/prepare-v2-[A-Za-z0-9]+")
                || !"us-east-2".equals(environment.getOrDefault("DB_SECRET_REGION", "us-east-2"))
                || environment.containsKey("DB_USER") || environment.containsKey("DB_PASSWORD")
                || environment.containsKey("MASTER_SECRET_ARN")) {
            throw new IllegalStateException("Preparation requires the dedicated Ohio v2 application secret and target");
        }
    }

    @Override public Map<String, Object> handleRequest(Map<String, Object> event, Context context) {
        String run;
        try {
            var request = json.valueToTree(event);
            if (!"POST".equals(request.path("requestContext").path("http").path("method").asText())) {
                return response(405, Map.of("error", "METHOD_NOT_ALLOWED", "retryable", false));
            }
            run = null;
            String type = "";
            var headers = request.path("headers").fields();
            while (headers.hasNext()) {
                var header = headers.next();
                if ("x-tlq-run-id".equalsIgnoreCase(header.getKey())) run = header.getValue().asText();
                if ("content-type".equalsIgnoreCase(header.getKey())) type = header.getValue().asText();
            }
            if (run == null || !run.matches("[A-Za-z0-9-]{1,128}")
                    || !type.matches("(?i)application/json(?:;\\s*charset=utf-8)?")) throw new IllegalArgumentException();
            var body = request.path("body");
            var encoded = request.path("isBase64Encoded");
            if (!body.isTextual() || body.textValue().length() > 4096
                    || (!encoded.isMissingNode() && !encoded.isBoolean())) throw new IllegalArgumentException();
            byte[] bytes = encoded.asBoolean(false) ? Base64.getDecoder().decode(body.textValue())
                : body.textValue().getBytes(StandardCharsets.UTF_8);
            if (bytes.length > 4096) throw new IllegalArgumentException();
            String text = StandardCharsets.UTF_8.newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(bytes)).toString();
            var payload = json.readTree(text);
            if (payload == null || !payload.isObject() || payload.size() != 2
                    || !"prepare".equals(payload.path("operation").asText())
                    || !payload.path("acknowledgeDdlAutoCommit").isBoolean()
                    || !payload.path("acknowledgeDdlAutoCommit").booleanValue()) throw new IllegalArgumentException();
        } catch (Exception failure) {
            return response(400, Map.of("error", "INVALID_PREPARATION_REQUEST", "retryable", false));
        }
        long started = System.nanoTime();
        try {
            preparer.prepare();
            return response(200, Map.of("status", "PASSED", "stage", "COMPLETE", "runId", run,
                "database", database, "rulesVersion", "teammate-payment-aggregates-v1",
                "ddlElapsedMs", (System.nanoTime() - started) / 1_000_000.0));
        } catch (Exception failure) {
            return response(500, Map.of("error", "PREPARATION_FAILED", "possiblePartialDdl", true,
                "retryable", false, "message", "Stop and reconcile; preparation is not automatically retried"));
        }
    }

    private Map<String, Object> response(int status, Object payload) {
        try {
            return Map.of("statusCode", status, "isBase64Encoded", false,
                "headers", Map.of("content-type", "application/json; charset=utf-8"),
                "body", json.writeValueAsString(payload));
        } catch (Exception failure) { throw new IllegalStateException("Preparation response unavailable"); }
    }
}
