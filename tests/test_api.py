from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_analyze_empty():
    r = client.post("/analyze-code", json={"code": ""})
    assert r.status_code == 400
