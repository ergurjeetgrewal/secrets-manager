"""Live SDK → FastAPI via TestClient transport (CI-friendly, no Docker)."""

from __future__ import annotations

import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

# Allow importing the sibling SDK package without install
_SDK_ROOT = Path(__file__).resolve().parents[2] / "sdks" / "python"
if str(_SDK_ROOT) not in sys.path:
    sys.path.insert(0, str(_SDK_ROOT))

from secrets_manager import ApiError, Client  # noqa: E402


class _TestClientTransport(httpx.BaseTransport):
    """Route sync httpx requests through Starlette TestClient."""

    def __init__(self, test_client: TestClient) -> None:
        self._tc = test_client

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        query = request.url.query
        if isinstance(query, (bytes, bytearray)):
            query = query.decode("utf-8")
        if query:
            path = f"{path}?{query}"
        headers = {k: v for k, v in request.headers.items() if k.lower() != "host"}
        r = self._tc.request(
            request.method,
            path,
            headers=headers,
            content=request.content,
        )
        return httpx.Response(
            status_code=r.status_code,
            headers=r.headers,
            content=r.content,
            request=request,
        )

    def close(self) -> None:
        return


@pytest.fixture()
def sdk(client, bootstrap_token):
    transport = _TestClientTransport(client)
    with Client(base_url="http://test", token=bootstrap_token, transport=transport) as c:
        yield c


def test_sdk_health_and_firm(sdk):
    health = sdk.health()
    assert "service" in health
    firm = sdk.firms.me()
    assert firm["slug"] == "default"


def test_sdk_secrets_round_trip(sdk):
    sdk.secrets.create("sdk/live", "secret-one", description="live")
    assert sdk.secrets.get("sdk/live") == "secret-one"
    meta = sdk.secrets.describe("sdk/live")
    assert meta["stages"]["CURRENT"] == 1
    sdk.secrets.put("sdk/live", "secret-two")
    assert sdk.secrets.get("sdk/live") == "secret-two"
    assert sdk.secrets.get("sdk/live", stage="PREVIOUS") == "secret-one"
    names = {s["name"] for s in sdk.secrets.list()}
    assert "sdk/live" in names
    sdk.secrets.delete("sdk/live")
    with pytest.raises(ApiError) as ei:
        sdk.secrets.get("sdk/live")
    assert ei.value.status == 404


def test_sdk_parameters_secure(sdk):
    sdk.parameters.put("/sdk/host", "h1")
    assert sdk.parameters.get("/sdk/host") == "h1"
    sdk.parameters.put("/sdk/pw", "p@ss", type="SECURE_STRING")
    assert sdk.parameters.get("/sdk/pw") is None
    assert sdk.parameters.get("/sdk/pw", decrypt=True) == "p@ss"
    listed = sdk.parameters.list(path="/sdk")
    assert {p["name"] for p in listed} >= {"/sdk/host", "/sdk/pw"}
    sdk.parameters.delete("/sdk/host")


def test_sdk_auth_failure(client):
    transport = _TestClientTransport(client)
    with Client(base_url="http://test", token="nope", transport=transport) as c:
        with pytest.raises(ApiError) as ei:
            c.secrets.list()
        assert ei.value.status == 401
