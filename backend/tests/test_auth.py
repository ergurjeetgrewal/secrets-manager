def test_missing_auth(client):
    resp = client.get("/api/v1/secrets")
    assert resp.status_code == 401
    body = resp.json()
    assert body["status"] == 401


def test_invalid_token(client):
    resp = client.get("/api/v1/secrets", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401
    assert resp.json()["status"] == 401


def test_bootstrap_token_me(client, auth_header):
    resp = client.get("/api/v1/tokens/me", headers=auth_header)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["is_bootstrap"] is True
    assert "admin" in data["scopes"]


def test_create_and_revoke_token(client, auth_header):
    resp = client.post(
        "/api/v1/tokens",
        json={"name": "ci", "scopes": "secrets:read"},
        headers=auth_header,
    )
    assert resp.status_code == 201
    data = resp.json()["data"]
    raw = data["token"]
    token_id = data["id"]

    ok = client.get("/api/v1/secrets", headers={"Authorization": f"Bearer {raw}"})
    assert ok.status_code == 200

    # write scope missing
    denied = client.post(
        "/api/v1/secrets",
        json={"name": "x", "secret_string": "y"},
        headers={"Authorization": f"Bearer {raw}"},
    )
    assert denied.status_code == 403

    rev = client.delete(f"/api/v1/tokens/{token_id}", headers=auth_header)
    assert rev.status_code == 200

    dead = client.get("/api/v1/secrets", headers={"Authorization": f"Bearer {raw}"})
    assert dead.status_code == 401
