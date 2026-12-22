"""Assert Prosbro-style {status, message, data} on success and failure paths."""


def test_success_envelope_shape(client, auth_header):
    resp = client.get("/api/v1/firms/me", headers=auth_header)
    assert resp.status_code == 200
    body = resp.json()
    assert set(body.keys()) == {"status", "message", "data"}
    assert body["status"] == 200
    assert isinstance(body["message"], str)
    assert body["data"]["slug"] == "default"


def test_auth_failure_envelope(client):
    resp = client.get("/api/v1/secrets")
    assert resp.status_code == 401
    body = resp.json()
    assert body["status"] == 401
    assert "message" in body
    assert body.get("data") is None


def test_not_found_envelope(client, auth_header):
    resp = client.get("/api/v1/secrets/does-not-exist", headers=auth_header)
    assert resp.status_code == 404
    body = resp.json()
    assert body["status"] == 404
    assert "not found" in body["message"].lower()


def test_validation_envelope(client, auth_header):
    resp = client.post(
        "/api/v1/secrets",
        json={"name": "", "secret_string": "x"},
        headers=auth_header,
    )
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == 422
    assert body["message"] == "Validation error"
    assert "errors" in body["data"]


def test_forbidden_scope_envelope(client, auth_header):
    create = client.post(
        "/api/v1/tokens",
        json={"name": "ro", "scopes": "params:read"},
        headers=auth_header,
    )
    assert create.status_code == 201
    token = create.json()["data"]["token"]
    resp = client.get(
        "/api/v1/secrets",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
    body = resp.json()
    assert body["status"] == 403
    assert "scope" in body["message"].lower()
