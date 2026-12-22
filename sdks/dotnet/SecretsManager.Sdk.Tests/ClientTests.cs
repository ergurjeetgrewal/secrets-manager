using System.Net;
using System.Text;
using SecretsManager.Sdk;
using Xunit;

public class ClientTests
{
    private sealed class ScriptedHandler : HttpMessageHandler
    {
        private readonly Func<HttpRequestMessage, HttpResponseMessage> _handler;
        public ScriptedHandler(Func<HttpRequestMessage, HttpResponseMessage> handler) => _handler = handler;
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
            => Task.FromResult(_handler(request));
    }

    private static Client Make(Func<HttpRequestMessage, string> body)
    {
        var http = new HttpClient(new ScriptedHandler(req =>
        {
            var json = body(req);
            return new HttpResponseMessage(HttpStatusCode.OK)
            {
                Content = new StringContent(json, Encoding.UTF8, "application/json")
            };
        }))
        {
            BaseAddress = new Uri("http://sm.test/")
        };
        return new Client("http://sm.test", "tok", http);
    }

    [Fact]
    public async Task Health_ParsesEnvelope()
    {
        using var client = Make(_ => """{"status":200,"message":"OK","data":{"service":"x"}}""");
        var data = await client.HealthAsync();
        Assert.Equal("x", data!["service"]!.ToString());
    }

    [Fact]
    public async Task Secrets_Get_ReturnsValue()
    {
        using var client = Make(req =>
        {
            Assert.Contains("with_value=true", req.RequestUri!.Query);
            return """{"status":200,"message":"OK","data":{"secret_string":"val"}}""";
        });
        Assert.Equal("val", await client.Secrets.GetAsync("app/key"));
    }

    [Fact]
    public async Task AuthFailure_ThrowsApiError()
    {
        var http = new HttpClient(new ScriptedHandler(_ => new HttpResponseMessage(HttpStatusCode.Unauthorized)
        {
            Content = new StringContent("""{"status":401,"message":"Invalid API token","data":null}""", Encoding.UTF8, "application/json")
        }))
        { BaseAddress = new Uri("http://sm.test/") };
        using var client = new Client("http://sm.test", "bad", http);
        var ex = await Assert.ThrowsAsync<ApiError>(() => client.Secrets.ListAsync());
        Assert.Equal(401, ex.Status);
    }

    [Fact]
    public async Task Parameters_PutGet()
    {
        using var client = Make(req =>
        {
            if (req.Method == HttpMethod.Put)
                return """{"status":200,"message":"Parameter saved","data":{"name":"/prod/host"}}""";
            return """{"status":200,"message":"OK","data":{"value":"db.internal"}}""";
        });
        await client.Parameters.PutAsync("/prod/host", "db.internal");
        Assert.Equal("db.internal", await client.Parameters.GetAsync("/prod/host"));
    }
}
