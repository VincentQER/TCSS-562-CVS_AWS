import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Set;
import software.amazon.awssdk.auth.credentials.AnonymousCredentialsProvider;
import software.amazon.awssdk.core.client.config.ClientOverrideConfiguration;
import software.amazon.awssdk.http.ExecutableHttpRequest;
import software.amazon.awssdk.http.HttpExecuteRequest;
import software.amazon.awssdk.http.HttpExecuteResponse;
import software.amazon.awssdk.http.SdkHttpClient;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.retries.StandardRetryStrategy;
import software.amazon.awssdk.services.secretsmanager.SecretsManagerClient;

/** Offline only: anonymous identity and a transport that cannot make network requests. */
public class NoNetworkSecretRequest {
    static final ObjectMapper JSON = new ObjectMapper();
    static final class Capture implements SdkHttpClient {
        final ArrayList<Map<String,Object>> captured = new ArrayList<>();
        @Override public ExecutableHttpRequest prepareRequest(HttpExecuteRequest request) {
            try {
                byte[] body = request.contentStreamProvider().orElseThrow().newStream().readAllBytes();
                var parsed = JSON.readTree(body);
                var keys = new java.util.HashSet<String>(); parsed.fieldNames().forEachRemaining(keys::add);
                if (!keys.equals(Set.of("SecretId", "VersionId", "VersionStage"))) throw new IllegalStateException("Unexpected request fields");
                Map<String,Object> row = new LinkedHashMap<>();
                for (String key : Set.of("SecretId", "VersionId", "VersionStage")) row.put(key, parsed.path(key).textValue());
                row.put("endpointHost", request.httpRequest().host()); row.put("method", request.httpRequest().method().name());
                captured.add(row);
            } catch (Exception failure) { throw new IllegalStateException("Offline request capture failed"); }
            return new ExecutableHttpRequest() {
                @Override public HttpExecuteResponse call() throws IOException { throw new IOException("OFFLINE_TRANSPORT_DISABLED"); }
                @Override public void abort() { }
            };
        }
        @Override public void close() { }
    }
    public static void main(String[] args) throws Exception {
        if (args.length != 2) throw new IllegalArgumentException("Expected safe pin input and new report path");
        Path output = Path.of(args[1]); if (Files.exists(output)) throw new IllegalStateException("Output exists");
        var input = JSON.readTree(Files.readString(Path.of(args[0]), StandardCharsets.UTF_8));
        var capture = new Capture();
        try (var client = SecretsManagerClient.builder().region(Region.US_EAST_2)
                .credentialsProvider(AnonymousCredentialsProvider.create()).httpClient(capture)
                .overrideConfiguration(ClientOverrideConfiguration.builder().retryStrategy(StandardRetryStrategy.builder().maxAttempts(1).build())
                    .apiCallTimeout(java.time.Duration.ofSeconds(2)).build()).build()) {
            for (var item : input) {
                String arn = item.path("arn").textValue(), version = item.path("version").textValue();
                if (arn == null || !arn.startsWith("arn:aws:secretsmanager:us-east-2:803964124311:secret:tcss562-sync/rds-v1/"))
                    throw new IllegalArgumentException("Unexpected diagnostic ARN");
                int before = capture.captured.size();
                try { client.getSecretValue(r -> r.secretId(arn).versionId(version).versionStage("AWSCURRENT")); }
                catch (Exception ignored) { /* Deliberate local transport failure. No SDK payload is logged. */ }
                if (capture.captured.size() != before + 1) throw new IllegalStateException("Expected exactly one local marshalled request");
                var actual = capture.captured.get(before);
                if (!arn.equals(actual.get("SecretId")) || !version.equals(actual.get("VersionId"))
                        || !"AWSCURRENT".equals(actual.get("VersionStage"))
                        || !"secretsmanager.us-east-2.amazonaws.com".equals(actual.get("endpointHost")))
                    throw new IllegalStateException("Marshalled request mismatch");
            }
        }
        var report = Map.of("status", "PASSED_OFFLINE_ONLY", "realAwsRequests", 0, "realCredentialsUsed", false,
            "secretValuesRead", false, "captures", capture.captured,
            "historicalWireRequestReconstructed", false);
        Files.writeString(output, JSON.writerWithDefaultPrettyPrinter().writeValueAsString(report) + "\n");
        System.out.println("PASS: local SDK request fields only; network disabled; no real credentials or Secret values");
    }
}
