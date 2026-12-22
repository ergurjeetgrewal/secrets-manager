def test_secret_crud_and_stages(client, auth_header):
    create = client.post(
        "/api/v1/secrets",
        json={"name": "app/key", "description": "demo", "secret_string": "v1-value"},
        headers=auth_header,
    )
    assert create.status_code == 201
    body = create.json()["data"]
    assert body["name"] == "app/key"
    assert body["stages"]["CURRENT"] == 1

    # duplicate
    dup = client.post(
        "/api/v1/secrets",
        json={"name": "app/key", "secret_string": "x"},
        headers=auth_header,
    )
    assert dup.status_code == 409

    got = client.get("/api/v1/secrets/app/key?with_value=true", headers=auth_header)
    assert got.status_code == 200
    assert got.json()["data"]["secret_string"] == "v1-value"
    assert got.json()["data"]["version"] == 1

    put = client.put(
        "/api/v1/secrets/app/key",
        json={"secret_string": "v2-value", "promote_to_current": True},
        headers=auth_header,
    )
    assert put.status_code == 200
    stages = put.json()["data"]["stages"]
    assert stages["CURRENT"] == 2
    assert stages["PREVIOUS"] == 1

    current = client.get(
        "/api/v1/secrets/app/key?with_value=true&stage=CURRENT",
        headers=auth_header,
    )
    assert current.json()["data"]["secret_string"] == "v2-value"

    previous = client.get(
        "/api/v1/secrets/app/key?with_value=true&stage=PREVIOUS",
        headers=auth_header,
    )
    assert previous.json()["data"]["secret_string"] == "v1-value"

    listed = client.get("/api/v1/secrets", headers=auth_header)
    assert len(listed.json()["data"]) == 1

    deleted = client.delete("/api/v1/secrets/app/key", headers=auth_header)
    assert deleted.status_code == 200
    assert client.get("/api/v1/secrets/app/key", headers=auth_header).status_code == 404


def test_secret_pending_stage(client, auth_header):
    client.post(
        "/api/v1/secrets",
        json={"name": "rotating", "secret_string": "current"},
        headers=auth_header,
    )
    put = client.put(
        "/api/v1/secrets/rotating",
        json={"secret_string": "pending-val", "promote_to_current": False},
        headers=auth_header,
    )
    assert put.status_code == 200
    assert put.json()["data"]["stages"]["CURRENT"] == 1
    assert put.json()["data"]["stages"]["PENDING"] == 2

    pending = client.get(
        "/api/v1/secrets/rotating?with_value=true&stage=PENDING",
        headers=auth_header,
    )
    assert pending.json()["data"]["secret_string"] == "pending-val"
