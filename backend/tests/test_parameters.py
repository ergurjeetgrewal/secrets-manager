def test_parameters_string_and_secure(client, auth_header):
    put = client.put(
        "/api/v1/parameters",
        json={
            "name": "/prod/api/db-host",
            "type": "STRING",
            "value": "db.internal",
        },
        headers=auth_header,
    )
    assert put.status_code == 200

    got = client.get("/api/v1/parameters/prod/api/db-host", headers=auth_header)
    assert got.status_code == 200
    assert got.json()["data"]["value"] == "db.internal"
    assert got.json()["data"]["type"] == "STRING"

    secure = client.put(
        "/api/v1/parameters",
        json={
            "name": "/prod/api/db-password",
            "type": "SECURE_STRING",
            "value": "s3cret",
        },
        headers=auth_header,
    )
    assert secure.status_code == 200

    masked = client.get(
        "/api/v1/parameters/prod/api/db-password",
        headers=auth_header,
    )
    assert masked.status_code == 200
    assert masked.json()["data"]["value"] is None

    decrypted = client.get(
        "/api/v1/parameters/prod/api/db-password?with_decryption=true",
        headers=auth_header,
    )
    assert decrypted.json()["data"]["value"] == "s3cret"

    listed = client.get("/api/v1/parameters?path=/prod", headers=auth_header)
    assert listed.status_code == 200
    names = {p["name"] for p in listed.json()["data"]}
    assert "/prod/api/db-host" in names
    assert "/prod/api/db-password" in names

    deleted = client.delete("/api/v1/parameters/prod/api/db-host", headers=auth_header)
    assert deleted.status_code == 200


def test_string_list_and_overwrite(client, auth_header):
    client.put(
        "/api/v1/parameters",
        json={"name": "/list", "type": "STRING_LIST", "value": "a,b,c"},
        headers=auth_header,
    )
    conflict = client.put(
        "/api/v1/parameters",
        json={"name": "/list", "type": "STRING_LIST", "value": "x"},
        headers=auth_header,
    )
    assert conflict.status_code == 409

    over = client.put(
        "/api/v1/parameters",
        json={"name": "/list", "type": "STRING_LIST", "value": "x,y", "overwrite": True},
        headers=auth_header,
    )
    assert over.status_code == 200
    assert over.json()["data"]["version"] == 2

    got = client.get("/api/v1/parameters/list", headers=auth_header)
    assert got.json()["data"]["value"] == "x,y"


def test_parameter_firm_isolation(client, auth_header, second_firm_token):
    client.put(
        "/api/v1/parameters",
        json={"name": "/only-a", "type": "STRING", "value": "a"},
        headers=auth_header,
    )
    other = {"Authorization": f"Bearer {second_firm_token}"}
    assert client.get("/api/v1/parameters/only-a", headers=other).status_code == 404
