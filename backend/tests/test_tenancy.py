def test_firm_isolation_secrets(client, auth_header, second_firm_token):
    # Firm A creates a secret
    r = client.post(
        "/api/v1/secrets",
        json={"name": "db/password", "secret_string": "firm-a-secret"},
        headers=auth_header,
    )
    assert r.status_code == 201

    # Firm B cannot see or get it
    other = {"Authorization": f"Bearer {second_firm_token}"}
    listed = client.get("/api/v1/secrets", headers=other)
    assert listed.status_code == 200
    assert listed.json()["data"] == []

    got = client.get("/api/v1/secrets/db/password?with_value=true", headers=other)
    assert got.status_code == 404

    # Firm A still can
    a_got = client.get("/api/v1/secrets/db/password?with_value=true", headers=auth_header)
    assert a_got.status_code == 200
    assert a_got.json()["data"]["secret_string"] == "firm-a-secret"


def test_firm_me(client, auth_header):
    resp = client.get("/api/v1/firms/me", headers=auth_header)
    assert resp.status_code == 200
    assert resp.json()["data"]["slug"] == "default"
