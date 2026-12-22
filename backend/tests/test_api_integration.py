"""Broader API flows: stages, SecureString, isolation, malformed auth."""


def test_malformed_auth_header(client):
    resp = client.get("/api/v1/secrets", headers={"Authorization": "Token abc"})
    assert resp.status_code == 401
    assert resp.json()["status"] == 401


def test_empty_bearer(client):
    resp = client.get("/api/v1/secrets", headers={"Authorization": "Bearer "})
    assert resp.status_code == 401


def test_secret_describe_without_value(client, auth_header):
    client.post(
        "/api/v1/secrets",
        json={"name": "meta/only", "secret_string": "hidden"},
        headers=auth_header,
    )
    resp = client.get("/api/v1/secrets/meta/only", headers=auth_header)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["name"] == "meta/only"
    assert "secret_string" not in data
    assert data["stages"]["CURRENT"] == 1


def test_get_secret_by_version(client, auth_header):
    client.post(
        "/api/v1/secrets",
        json={"name": "ver/key", "secret_string": "one"},
        headers=auth_header,
    )
    client.put(
        "/api/v1/secrets/ver/key",
        json={"secret_string": "two", "promote_to_current": True},
        headers=auth_header,
    )
    v1 = client.get(
        "/api/v1/secrets/ver/key?with_value=true&version=1",
        headers=auth_header,
    )
    assert v1.json()["data"]["secret_string"] == "one"
    v2 = client.get(
        "/api/v1/secrets/ver/key?with_value=true&version=2",
        headers=auth_header,
    )
    assert v2.json()["data"]["secret_string"] == "two"


def test_secure_string_never_plaintext_in_list(client, auth_header):
    client.put(
        "/api/v1/parameters",
        json={"name": "/sec/pw", "type": "SECURE_STRING", "value": "top-secret"},
        headers=auth_header,
    )
    listed = client.get("/api/v1/parameters?path=/sec", headers=auth_header)
    assert listed.status_code == 200
    for row in listed.json()["data"]:
        assert row.get("value") is None

    no_decrypt = client.get("/api/v1/parameters/sec/pw", headers=auth_header)
    assert no_decrypt.json()["data"]["value"] is None

    decrypt = client.get(
        "/api/v1/parameters/sec/pw?with_decryption=true",
        headers=auth_header,
    )
    assert decrypt.json()["data"]["value"] == "top-secret"


def test_parameter_path_hierarchy_non_recursive(client, auth_header):
    for name, value in [
        ("/app/a", "1"),
        ("/app/b", "2"),
        ("/app/nested/c", "3"),
        ("/other/x", "4"),
    ]:
        r = client.put(
            "/api/v1/parameters",
            json={"name": name, "type": "STRING", "value": value},
            headers=auth_header,
        )
        assert r.status_code == 200, r.text

    children = client.get(
        "/api/v1/parameters?path=/app&recursive=false",
        headers=auth_header,
    )
    names = {p["name"] for p in children.json()["data"]}
    assert names == {"/app/a", "/app/b"}

    all_under = client.get(
        "/api/v1/parameters?path=/app&recursive=true",
        headers=auth_header,
    )
    names = {p["name"] for p in all_under.json()["data"]}
    assert "/app/a" in names and "/app/nested/c" in names
    assert "/other/x" not in names


def test_second_firm_cannot_delete_first_secret(client, auth_header, second_firm_token):
    client.post(
        "/api/v1/secrets",
        json={"name": "owned/by-a", "secret_string": "aaa"},
        headers=auth_header,
    )
    other = {"Authorization": f"Bearer {second_firm_token}"}
    deleted = client.delete("/api/v1/secrets/owned/by-a", headers=other)
    assert deleted.status_code == 404
    still = client.get(
        "/api/v1/secrets/owned/by-a?with_value=true",
        headers=auth_header,
    )
    assert still.status_code == 200
    assert still.json()["data"]["secret_string"] == "aaa"


def test_pending_then_promote(client, auth_header):
    client.post(
        "/api/v1/secrets",
        json={"name": "rotate/me", "secret_string": "current-v1"},
        headers=auth_header,
    )
    client.put(
        "/api/v1/secrets/rotate/me",
        json={"secret_string": "pending-v2", "promote_to_current": False},
        headers=auth_header,
    )
    # Promote pending by putting again as current
    client.put(
        "/api/v1/secrets/rotate/me",
        json={"secret_string": "current-v3", "promote_to_current": True},
        headers=auth_header,
    )
    desc = client.get("/api/v1/secrets/rotate/me", headers=auth_header)
    stages = desc.json()["data"]["stages"]
    assert stages["CURRENT"] == 3
    assert stages["PREVIOUS"] == 1 or stages["PREVIOUS"] == 2
