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


def test_firms_me(api):
    api.get("/api/v1/firms/me").respond(
        200,
        json={"status": 200, "message": "OK", "data": {"id": "1", "slug": "default"}},
    )
    with Client(base_url="http://sm.test", token="t") as client:
        assert client.firms.me()["slug"] == "default"


def test_secrets_crud(api):
    api.post("/api/v1/secrets").respond(
        201,
        json={
            "status": 201,
            "message": "Secret created",
            "data": {"name": "app/key", "stages": {"CURRENT": 1}},
        },
    )
    api.get("/api/v1/secrets/app/key").respond(
        200,
        json={
            "status": 200,
            "message": "OK",
            "data": {"name": "app/key", "version": 1, "secret_string": "val"},
        },
    )
    api.put("/api/v1/secrets/app/key").respond(
        200,
        json={"status": 200, "message": "Secret updated", "data": {"stages": {"CURRENT": 2}}},
    )
    api.get("/api/v1/secrets").respond(200, json={"status": 200, "message": "OK", "data": []})
    api.delete("/api/v1/secrets/app/key").respond(
        200, json={"status": 200, "message": "Secret deleted", "data": None}
    )
    with Client(base_url="http://sm.test", token="t") as client:
        created = client.secrets.create("app/key", "val")
        assert created["name"] == "app/key"
        assert client.secrets.get("app/key") == "val"
        client.secrets.put("app/key", "v2")
        assert client.secrets.list() == []
        client.secrets.delete("app/key")


def test_api_error(api):
    api.get("/api/v1/secrets").respond(
        401, json={"status": 401, "message": "Invalid API token", "data": None}
    )
    with Client(base_url="http://sm.test", token="bad") as client:
        with pytest.raises(ApiError) as ei:
            client.secrets.list()
        assert ei.value.status == 401
        assert ei.value.message == "Invalid API token"


def test_missing_envelope(api):
    api.get("/health").respond(200, json={"ok": True})
    with Client(base_url="http://sm.test", token="t") as client:
        with pytest.raises(ApiError):
            client.health()


def test_parameters_put_get_list(api):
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
    api.get("/api/v1/parameters").respond(
        200,
        json={"status": 200, "message": "OK", "data": [{"name": "/prod/host"}]},
    )
    with Client(base_url="http://sm.test", token="t") as client:
        client.parameters.put("/prod/host", "db.internal")
        assert client.parameters.get("/prod/host") == "db.internal"
        assert len(client.parameters.list(path="/prod")) == 1
