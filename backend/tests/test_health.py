from fastapi.testclient import TestClient

from app.main import app


def test_health_is_public_and_minimal():
    res = TestClient(app).get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"data": {"status": "ok"}}
