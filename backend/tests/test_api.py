import os
os.environ["DATABASE_URL"] = "sqlite:///./test_resolveiq.db"
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_create_and_list_incident():
    created = client.post("/api/v1/incidents", json={
        "title": "Payment API returning HTTP 503",
        "description": "Checkout intermittently fails",
        "category": "application", "priority": "high"
    })
    assert created.status_code == 201
    assert created.json()["title"] == "Payment API returning HTTP 503"
    listed = client.get("/api/v1/incidents")
    assert listed.status_code == 200
    assert any(item["id"] == created.json()["id"] for item in listed.json())

def test_log_analysis_flags_error():
    response = client.post("/api/v1/logs/analyze", json={
        "lines": ["INFO startup complete", "ERROR database connection refused"]
    })
    assert response.status_code == 200
    assert response.json()["error_count"] == 1
    assert response.json()["findings"][0]["categories"] == ["database"]
