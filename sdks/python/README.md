# secrets-manager Python SDK

Thin HTTP client for the native secrets-manager API.

```python
from secrets_manager import Client

client = Client(base_url="http://127.0.0.1:8000", token="…")
client.secrets.create("app/db", "s3cret")
print(client.secrets.get("app/db"))
client.parameters.put("/prod/host", "db.internal")
print(client.parameters.get("/prod/host"))
```

## Install (editable)

```bash
cd sdks/python
pip install -e ".[dev]"
pytest
```

Publish name is provisional (`secrets-manager-sdk`) until branding is finalized.
