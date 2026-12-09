package ch.bbw.m450.tictactoe.deployment;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;

import java.net.ConnectException;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Locale;

import static org.junit.jupiter.api.Assertions.*;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

@Timeout(12)
class EnvironmentConfigurationTest {
    private final String environment = setting("TARGET_ENVIRONMENT");
    private final URI frontend = endpoint("FRONTEND_URL");
    private final URI console = endpoint("CONSOLE_URL");
    private final HttpClient http = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(4))
            .followRedirects(HttpClient.Redirect.NEVER)
            .build();

    @Test
    @DisplayName("Z16 / ENV-01: Frontend uses this environment's console")
    void frontendUsesItsOwnConsole() throws Exception {
        String config = frontendConfig();
        assertTrue(config.contains("\"consoleUrl\":\"" + console + "\""), "Wrong configured console");
        assertTrue(config.contains("\"environment\":\"" + environment + "\""), "Wrong configured environment");
        var live = request(console.resolve("environment.json"));
        assertEquals(200, live.statusCode(), "The console must identify its environment");
        assertEquals("{\"environment\":\"" + environment + "\"}", live.body().trim(),
                "The console is running in a different environment");
    }

    @Test
    @DisplayName("Z16 / ENV-02: Staging banner is enabled only in Staging")
    void bannerMatchesEnvironment() throws Exception {
        assertTrue(frontendConfig().contains("\"banner\":\"" + (prod() ? "" : "STAGING") + "\""),
                "Unexpected banner in frontend runtime configuration");
    }

    @Test
    @DisplayName("Z17 / ENV-03: Prod does not expose SSH on port 22")
    void prodDoesNotExposeSsh() throws Exception {
        assumeTrue(prod(), "Only Prod has a no-SSH requirement");
        try (Socket socket = new Socket()) {
            try {
                socket.connect(new InetSocketAddress(console.getHost(), 22), 3000);
                fail("TCP/22 is reachable in Prod");
            } catch (ConnectException | SocketTimeoutException expected) {
                // A refused connection or a filtered port is expected.
            }
        }
    }

    @Test
    @DisplayName("Z17 / ENV-04: Prod does not expose diagnostic endpoints or a server banner")
    void prodDoesNotExposeDiagnostics() throws Exception {
        assumeTrue(prod(), "Public debug protection is required in Prod");
        assertEquals("https", console.getScheme());
        assertEquals("https", frontend.getScheme());
        var debug = request(console.resolve("debug/vars"));
        assertEquals(404, debug.statusCode(), "Diagnostic endpoint should not be exposed");
        assertFalse(debug.headers().firstValue("server").isPresent(), "Server product banner is exposed");
        String content = debug.body().toLowerCase(Locale.ROOT);
        assertFalse(content.contains("stack trace") || content.contains("exception") || content.contains("traceback"),
                "Response exposes diagnostic information");
    }

    private boolean prod() {
        return environment.equals("prod");
    }

    private String frontendConfig() throws Exception {
        assertTrue(prod() || environment.equals("staging"), "Expected staging or prod");
        var response = request(frontend.resolve("config.js"));
        assertEquals(200, response.statusCode(), "Frontend configuration must be reachable");
        assertTrue(response.body().startsWith("window.TICTACTEST_CONFIG = "), "Invalid frontend configuration");
        return response.body();
    }

    private HttpResponse<String> request(URI uri) throws Exception {
        var request = HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(5)).GET().build();
        return http.send(request, HttpResponse.BodyHandlers.ofString());
    }

    private static URI endpoint(String key) {
        URI uri = URI.create(setting(key));
        if (uri.getHost() == null || !("https".equals(uri.getScheme()) || "http".equals(uri.getScheme()))) {
            throw new IllegalArgumentException(key + " must be an HTTP(S) URL");
        }
        return uri;
    }

    private static String setting(String key) {
        String value = System.getenv(key);
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException("Missing environment variable " + key);
        }
        return value;
    }
}
