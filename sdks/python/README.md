# secrets-manager Python SDK

Thin HTTP client for the native secrets-manager API (`{status, message, data}` envelope).

## Install

```bash
pip install -e ".[dev]"   # from this directory
```

## Usage

```python
from secrets_manager import Client

client = Client(base_url="http://127.0.0.1:8000", token="YOUR_TOKEN")
client.secrets.create("app/db", "s3cret")
print(client.secrets.get("app/db"))
client.parameters.put("/prod/host", "db.internal")
print(client.parameters.get("/prod/host", decrypt=False))
```

## Tests

```bash
pytest
```

Publish name is provisional (`secrets-manager-sdk`) until branding is finalized.
