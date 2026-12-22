# SDKs

First-party clients for the native FastAPI API. All parse the Prosbro envelope `{status, message, data}` and authenticate with `Authorization: Bearer <token>`.

| SDK | Path | Tests |
|-----|------|-------|
| Python | [`python/`](python/) | `pytest` |
| TypeScript | [`typescript/`](typescript/) | `npm test` |
| Go | [`go/`](go/) | `go test ./...` |
| .NET | [`dotnet/`](dotnet/) | `dotnet test` |
| Java | [`java/`](java/) | `mvn test` |

Contract reference: [`../openapi/openapi.yaml`](../openapi/openapi.yaml).
