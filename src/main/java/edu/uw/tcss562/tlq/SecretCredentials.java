package edu.uw.tcss562.tlq;

import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.json.JsonMapper;
import java.time.Duration;
import java.util.function.LongSupplier;
import software.amazon.awssdk.core.client.config.ClientOverrideConfiguration;
import software.amazon.awssdk.retries.StandardRetryStrategy;
import software.amazon.awssdk.http.urlconnection.UrlConnectionHttpClient;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.secretsmanager.SecretsManagerClient;

/** Per-factory, synchronized in-memory cache; expired values are never a fallback. */
final class SecretCredentials {
    @FunctionalInterface interface Reader { String read(String arn, String region); }
    private final String arn;
    private final String region;
    private final long ttlNanos;
    private final Reader reader;
    private final LongSupplier clock;
    private DatabaseCredentials cached;
    private long fetchedAt;

    SecretCredentials(String arn, String region, int ttlSeconds, Reader reader, LongSupplier clock) {
        this.arn = arn;
        this.region = region;
        this.ttlNanos = Duration.ofSeconds(ttlSeconds).toNanos();
        this.reader = reader;
        this.clock = clock;
    }

    synchronized DatabaseCredentials get() {
        if (cached != null && clock.getAsLong() - fetchedAt < ttlNanos) return cached;
        cached = null;
        try {
            var mapper = JsonMapper.builder()
                .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION)
                .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS).build();
            var json = mapper.readTree(reader.read(arn, region));
            if (json == null || !json.isObject() || !json.path("username").isTextual()
                    || !json.path("password").isTextual()
                    || json.path("username").textValue().isEmpty()
                    || json.path("password").textValue().isEmpty()) {
                throw new IllegalStateException();
            }
            cached = new DatabaseCredentials(json.get("username").textValue(), json.get("password").textValue());
            fetchedAt = clock.getAsLong();
            return cached;
        } catch (Exception exception) {
            // Never retain SDK/parser exceptions: their messages can contain secret material.
            throw new IllegalStateException("Database secret unavailable or invalid");
        }
    }

    synchronized void invalidate() { cached = null; }

    static String readAws(String arn, String region) {
        // No credentials provider override: use the SDK default credentials chain.
        try (var client = SecretsManagerClient.builder().region(Region.of(region))
                .httpClientBuilder(UrlConnectionHttpClient.builder())
                .overrideConfiguration(ClientOverrideConfiguration.builder()
                    .apiCallTimeout(Duration.ofSeconds(5))
                    .apiCallAttemptTimeout(Duration.ofSeconds(4))
                    .retryStrategy(StandardRetryStrategy.builder().maxAttempts(1).build()).build()).build()) {
            return client.getSecretValue(request -> request.secretId(arn).versionStage("AWSCURRENT")).secretString();
        } catch (Exception exception) {
            throw new IllegalStateException("Database secret unavailable or invalid");
        }
    }
}
