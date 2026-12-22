package com.secretsmanager.sdk;

import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;

import static org.junit.jupiter.api.Assertions.*;

class ClientTest {
  private HttpServer server;
  private String base;

  @BeforeEach
  void setUp() throws IOException {
    server = HttpServer.create(new InetSocketAddress(0), 0);
    server.createContext("/health", ex -> write(ex, 200, "{\"status\":200,\"message\":\"OK\",\"data\":{\"service\":\"x\"}}"));
    server.createContext("/api/v1/secrets/app/key", ex -> {
      assertTrue(ex.getRequestURI().getQuery().contains("with_value=true"));
      write(ex, 200, "{\"status\":200,\"message\":\"OK\",\"data\":{\"secret_string\":\"val\"}}");
    });
    server.createContext("/api/v1/secrets", ex -> {
      if ("GET".equals(ex.getRequestMethod())) {
        write(ex, 401, "{\"status\":401,\"message\":\"Invalid API token\",\"data\":null}");
      } else {
        write(ex, 201, "{\"status\":201,\"message\":\"Secret created\",\"data\":{\"name\":\"app/key\"}}");
      }
    });
    server.createContext("/api/v1/parameters", ex ->
        write(ex, 200, "{\"status\":200,\"message\":\"Parameter saved\",\"data\":{\"name\":\"/prod/host\"}}"));
    server.createContext("/api/v1/parameters/prod/host", ex ->
        write(ex, 200, "{\"status\":200,\"message\":\"OK\",\"data\":{\"value\":\"db.internal\"}}"));
    server.start();
    base = "http://127.0.0.1:" + server.getAddress().getPort();
  }

  @AfterEach
  void tearDown() {
    server.stop(0);
  }

  private static void write(com.sun.net.httpserver.HttpExchange ex, int code, String body) throws IOException {
    byte[] bytes = body.getBytes(StandardCharsets.UTF_8);
    ex.getResponseHeaders().add("Content-Type", "application/json");
    ex.sendResponseHeaders(code, bytes.length);
    try (OutputStream os = ex.getResponseBody()) {
      os.write(bytes);
    }
  }

  @Test
  void healthAndSecretGet() {
    Client c = new Client(base, "tok");
    assertEquals("x", c.health().get("service"));
    assertEquals("val", c.secrets.get("app/key"));
  }

  @Test
  void authFailure() {
    Client c = new Client(base, "bad");
    ApiError err = assertThrows(ApiError.class, () -> c.secrets.list());
    assertEquals(401, err.getStatus());
  }

  @Test
  void parameters() {
    Client c = new Client(base, "tok");
    c.parameters.put("/prod/host", "db.internal", "STRING", false);
    assertEquals("db.internal", c.parameters.get("/prod/host", false));
  }
}
