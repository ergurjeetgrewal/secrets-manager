def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == 200
    assert body["message"] == "OK"
    assert body["data"]["service"] == "secrets-manager"


def test_ready(client):
    resp = client.get("/health/ready")
    assert resp.status_code in (200, 503)
    body = resp.json()
    assert "database" in body["data"]
    assert body["data"]["database"] is True
