import httpx
import pytest
import respx

from secrets_manager import ApiError, Client


@pytest.fixture
def api():
    with respx.mock(base_url="http://sm.test", assert_all_called=False) as router:
        yield router


def test_health(api):
    api.get("/health").respond(200, json={"status": 200, "message": "OK", "data": {"service": "x"}})
    with Client(base_url="http://sm.test", token="t") as client:
        assert client.health()["service"] == "x"


def test_secrets_get(api):
    api.get("/api/v1/secrets/app/key").respond(
        200,
        json={
            "status": 200,
            "message": "OK",
            "data": {"name": "app/key", "version": 1, "secret_string": "val"},
        },
    )
    with Client(base_url="http://sm.test", token="t") as client:
        assert client.secrets.get("app/key") == "val"


def test_api_error(api):
    api.get("/api/v1/secrets").respond(
        401, json={"status": 401, "message": "Invalid API token", "data": None}
    )
    with Client(base_url="http://sm.test", token="bad") as client:
        with pytest.raises(ApiError) as ei:
            client.secrets.list()
        assert ei.value.status == 401


def test_parameters_put_get(api):
    api.put("/api/v1/parameters").respond(
        200,
        json={
            "status": 200,
            "message": "Parameter saved",
            "data": {"name": "/prod/host", "type": "STRING", "version": 1},
        },
    )
    api.get("/api/v1/parameters/prod/host").respond(
        200,
        json={
            "status": 200,
            "message": "OK",
            "data": {"name": "/prod/host", "value": "db.internal"},
        },
    )
    with Client(base_url="http://sm.test", token="t") as client:
        client.parameters.put("/prod/host", "db.internal")
        assert client.parameters.get("/prod/host") == "db.internal"
