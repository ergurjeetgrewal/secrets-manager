package com.secretsmanager.sdk;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public final class Client {
  private final String baseUrl;
  private final String token;
  private final HttpClient http;
  private final ObjectMapper mapper = new ObjectMapper();

  public final SecretsApi secrets = new SecretsApi();
  public final ParametersApi parameters = new ParametersApi();
  public final FirmsApi firms = new FirmsApi();

  public Client(String baseUrl, String token) {
    this(baseUrl, token, HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build());
  }

  public Client(String baseUrl, String token, HttpClient http) {
    this.baseUrl = baseUrl.replaceAll("/$", "");
    this.token = token;
    this.http = http;
  }

  JsonNode request(String method, String path, Object body) {
    try {
      HttpRequest.Builder b = HttpRequest.newBuilder()
          .uri(URI.create(baseUrl + path))
          .timeout(Duration.ofSeconds(30))
          .header("Authorization", "Bearer " + token)
          .header("Accept", "application/json");
      if (body != null) {
        b.header("Content-Type", "application/json");
        b.method(method, HttpRequest.BodyPublishers.ofString(mapper.writeValueAsString(body)));
      } else {
        b.method(method, HttpRequest.BodyPublishers.noBody());
      }
      HttpResponse<String> resp = http.send(b.build(), HttpResponse.BodyHandlers.ofString());
      JsonNode envelope = mapper.readTree(resp.body());
      if (!envelope.has("status")) {
        throw new ApiError(resp.statusCode(), "Response missing Prosbro envelope", envelope);
      }
      int status = envelope.get("status").asInt();
      if (status >= 400 || resp.statusCode() >= 400) {
        throw new ApiError(status, envelope.path("message").asText(""), envelope.get("data"));
      }
      return envelope.get("data");
    } catch (ApiError e) {
      throw e;
    } catch (IOException | InterruptedException e) {
      throw new RuntimeException(e);
    }
  }

  public Map<String, Object> health() {
    return mapper.convertValue(request("GET", "/health", null), Map.class);
  }

  public final class FirmsApi {
    public Map<String, Object> me() {
      return mapper.convertValue(request("GET", "/api/v1/firms/me", null), Map.class);
    }
  }

  public final class SecretsApi {
    public Map<String, Object> create(String name, String secretString) {
      ObjectNode body = mapper.createObjectNode();
      body.put("name", name);
      body.put("secret_string", secretString);
      return mapper.convertValue(request("POST", "/api/v1/secrets", body), Map.class);
    }

    public Map<String, Object> describe(String name) {
      return mapper.convertValue(request("GET", "/api/v1/secrets/" + name, null), Map.class);
    }

    public String get(String name) {
      return get(name, null, null);
    }

    public String get(String name, String stage, Integer version) {
      StringBuilder q = new StringBuilder("with_value=true");
      if (stage != null) q.append("&stage=").append(enc(stage));
      if (version != null) q.append("&version=").append(version);
      JsonNode data = request("GET", "/api/v1/secrets/" + name + "?" + q, null);
      return data.get("secret_string").asText();
    }

    public Map<String, Object> put(String name, String secretString, boolean promoteToCurrent) {
      ObjectNode body = mapper.createObjectNode();
      body.put("secret_string", secretString);
      body.put("promote_to_current", promoteToCurrent);
      return mapper.convertValue(request("PUT", "/api/v1/secrets/" + name, body), Map.class);
    }

    public List<Map<String, Object>> list() {
      JsonNode data = request("GET", "/api/v1/secrets", null);
      List<Map<String, Object>> out = new ArrayList<>();
      data.forEach(n -> out.add(mapper.convertValue(n, Map.class)));
      return out;
    }

    public void delete(String name) {
      request("DELETE", "/api/v1/secrets/" + name, null);
    }
  }

  public final class ParametersApi {
    private String paramPath(String name) {
      return name.startsWith("/") ? name : "/" + name;
    }

    public Map<String, Object> put(String name, String value, String type, boolean overwrite) {
      ObjectNode body = mapper.createObjectNode();
      body.put("name", paramPath(name));
      body.put("value", value);
      body.put("type", type == null ? "STRING" : type);
      body.put("overwrite", overwrite);
      return mapper.convertValue(request("PUT", "/api/v1/parameters", body), Map.class);
    }

    public String get(String name, boolean decrypt) {
      String path = paramPath(name);
      JsonNode data = request("GET", "/api/v1/parameters" + path + "?with_decryption=" + decrypt, null);
      JsonNode v = data.get("value");
      return v == null || v.isNull() ? null : v.asText();
    }

    public List<Map<String, Object>> list(String path, boolean recursive) {
      StringBuilder q = new StringBuilder("recursive=" + recursive);
      if (path != null) q.append("&path=").append(enc(path));
      JsonNode data = request("GET", "/api/v1/parameters?" + q, null);
      List<Map<String, Object>> out = new ArrayList<>();
      data.forEach(n -> out.add(mapper.convertValue(n, Map.class)));
      return out;
    }

    public void delete(String name) {
      request("DELETE", "/api/v1/parameters" + paramPath(name), null);
    }
  }

  private static String enc(String s) {
    return URLEncoder.encode(s, StandardCharsets.UTF_8);
  }
}
