using System.Net.Http.Headers;
using System.Net.Http.Json;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace SecretsManager.Sdk;

public sealed class ApiEnvelope<T>
{
    [JsonPropertyName("status")]
    public int Status { get; set; }

    [JsonPropertyName("message")]
    public string Message { get; set; } = "";

    [JsonPropertyName("data")]
    public T? Data { get; set; }
}

public sealed class ApiError : Exception
{
    public int Status { get; }
    public object? ErrorData { get; }

    public ApiError(int status, string message, object? data = null)
        : base($"{status}: {message}")
    {
        Status = status;
        ErrorData = data;
    }
}

public sealed class Client : IDisposable
{
    private readonly HttpClient _http;
    private readonly bool _ownsHttp;

    public SecretsApi Secrets { get; }
    public ParametersApi Parameters { get; }
    public FirmsApi Firms { get; }

    public Client(string baseUrl, string token, HttpClient? httpClient = null)
    {
        _ownsHttp = httpClient is null;
        _http = httpClient ?? new HttpClient();
        _http.BaseAddress = new Uri(baseUrl.TrimEnd('/') + "/");
        _http.DefaultRequestHeaders.Authorization = new AuthenticationHeaderValue("Bearer", token);
        _http.DefaultRequestHeaders.Accept.Add(new MediaTypeWithQualityHeaderValue("application/json"));
        Secrets = new SecretsApi(this);
        Parameters = new ParametersApi(this);
        Firms = new FirmsApi(this);
    }

    internal async Task<T?> RequestAsync<T>(HttpMethod method, string path, object? body = null, CancellationToken ct = default)
    {
        using var req = new HttpRequestMessage(method, path.TrimStart('/'));
        if (body is not null)
        {
            req.Content = new StringContent(JsonSerializer.Serialize(body), Encoding.UTF8, "application/json");
        }
        using var resp = await _http.SendAsync(req, ct).ConfigureAwait(false);
        var envelope = await resp.Content.ReadFromJsonAsync<ApiEnvelope<T>>(cancellationToken: ct).ConfigureAwait(false)
            ?? throw new ApiError((int)resp.StatusCode, "Response missing Prosbro envelope");
        if (envelope.Status >= 400 || !resp.IsSuccessStatusCode)
        {
            throw new ApiError(envelope.Status, envelope.Message, envelope.Data);
        }
        return envelope.Data;
    }

    public Task<Dictionary<string, object?>?> HealthAsync(CancellationToken ct = default)
        => RequestAsync<Dictionary<string, object?>>(HttpMethod.Get, "health", ct: ct);

    public void Dispose()
    {
        if (_ownsHttp) _http.Dispose();
    }
}

public sealed class FirmsApi(Client client)
{
    public Task<Dictionary<string, object?>?> MeAsync(CancellationToken ct = default)
        => client.RequestAsync<Dictionary<string, object?>>(HttpMethod.Get, "api/v1/firms/me", ct: ct);
}

public sealed class SecretsApi(Client client)
{
    public Task<Dictionary<string, object?>?> CreateAsync(string name, string secretString, string? description = null, CancellationToken ct = default)
        => client.RequestAsync<Dictionary<string, object?>>(HttpMethod.Post, "api/v1/secrets", new
        {
            name,
            secret_string = secretString,
            description
        }, ct);

    public Task<Dictionary<string, object?>?> DescribeAsync(string name, CancellationToken ct = default)
        => client.RequestAsync<Dictionary<string, object?>>(HttpMethod.Get, $"api/v1/secrets/{name}", ct: ct);

    public async Task<string> GetAsync(string name, string? stage = null, int? version = null, CancellationToken ct = default)
    {
        var q = new List<string> { "with_value=true" };
        if (stage is not null) q.Add($"stage={Uri.EscapeDataString(stage)}");
        if (version is not null) q.Add($"version={version}");
        var data = await client.RequestAsync<Dictionary<string, object?>>(
            HttpMethod.Get, $"api/v1/secrets/{name}?{string.Join("&", q)}", ct: ct).ConfigureAwait(false)
            ?? throw new ApiError(500, "Empty data");
        return data["secret_string"]?.ToString()
            ?? throw new ApiError(500, "secret_string missing");
    }

    public Task<Dictionary<string, object?>?> PutAsync(string name, string secretString, bool promoteToCurrent = true, CancellationToken ct = default)
        => client.RequestAsync<Dictionary<string, object?>>(HttpMethod.Put, $"api/v1/secrets/{name}", new
        {
            secret_string = secretString,
            promote_to_current = promoteToCurrent
        }, ct);

    public Task<List<Dictionary<string, object?>>?> ListAsync(CancellationToken ct = default)
        => client.RequestAsync<List<Dictionary<string, object?>>>(HttpMethod.Get, "api/v1/secrets", ct: ct);

    public Task DeleteAsync(string name, CancellationToken ct = default)
        => client.RequestAsync<object>(HttpMethod.Delete, $"api/v1/secrets/{name}", ct: ct);
}

public sealed class ParametersApi(Client client)
{
    private static string ParamPath(string name) => name.StartsWith('/') ? name : "/" + name;

    public Task<Dictionary<string, object?>?> PutAsync(
        string name,
        string value,
        string type = "STRING",
        bool overwrite = false,
        string? description = null,
        CancellationToken ct = default)
        => client.RequestAsync<Dictionary<string, object?>>(HttpMethod.Put, "api/v1/parameters", new
        {
            name = ParamPath(name),
            value,
            type,
            overwrite,
            description
        }, ct);

    public async Task<string?> GetAsync(string name, bool decrypt = false, CancellationToken ct = default)
    {
        var path = ParamPath(name);
        var data = await client.RequestAsync<Dictionary<string, object?>>(
            HttpMethod.Get,
            $"api/v1/parameters{path}?with_decryption={decrypt.ToString().ToLowerInvariant()}",
            ct: ct).ConfigureAwait(false);
        return data?["value"]?.ToString();
    }

    public Task<List<Dictionary<string, object?>>?> ListAsync(string? path = null, bool recursive = true, CancellationToken ct = default)
    {
        var q = $"recursive={recursive.ToString().ToLowerInvariant()}";
        if (path is not null) q += $"&path={Uri.EscapeDataString(path)}";
        return client.RequestAsync<List<Dictionary<string, object?>>>(HttpMethod.Get, $"api/v1/parameters?{q}", ct: ct);
    }

    public Task DeleteAsync(string name, CancellationToken ct = default)
        => client.RequestAsync<object>(HttpMethod.Delete, $"api/v1/parameters{ParamPath(name)}", ct: ct);
}
