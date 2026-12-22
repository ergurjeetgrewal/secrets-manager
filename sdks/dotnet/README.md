# SecretsManager.Sdk (.NET)

C# client for the native secrets-manager HTTP API.

## Install

```bash
dotnet add package SecretsManager.Sdk
# or from this folder:
dotnet build
```

## Usage

```csharp
using SecretsManager.Sdk;

using var client = new Client("http://127.0.0.1:8000", "YOUR_TOKEN");
await client.Secrets.CreateAsync("app/db", "s3cret");
Console.WriteLine(await client.Secrets.GetAsync("app/db"));
await client.Parameters.PutAsync("/prod/host", "db.internal");
```

## Tests

```bash
dotnet test
```
