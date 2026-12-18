from fastapi.testclient import TestClient

from app.main import app


def test_health_is_public_and_minimal():
    res = TestClient(app).get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["data"] == {"status": "ok"}
    assert body["requestId"] == res.headers["X-Request-ID"]


def test_unknown_route_uses_error_envelope():
    res = TestClient(app).get("/api/v1/nope")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "not_found"
