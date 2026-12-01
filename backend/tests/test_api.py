import os
os.environ.setdefault("DATABASE_URL", "sqlite:///./test_resolveiq.db")

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def create_test_incident(priority="high"):
    return client.post("/api/v1/incidents", json={
        "title": "Payment API returning HTTP 503",
        "description": "Checkout intermittently fails",
        "category": "application",
        "priority": priority
    })

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_create_and_list_incident():
    created = create_test_incident()
    assert created.status_code == 201
    assert created.json()["title"] == "Payment API returning HTTP 503"
    listed = client.get("/api/v1/incidents")
    assert listed.status_code == 200
    assert any(item["id"] == created.json()["id"] for item in listed.json())

def test_incident_filtering_and_validation():
    created = create_test_incident("critical")
    assert created.status_code == 201
    filtered = client.get("/api/v1/incidents", params={"priority": "critical", "category": "application"})
    assert filtered.status_code == 200
    assert all(item["priority"] == "critical" for item in filtered.json())
    invalid = client.get("/api/v1/incidents", params={"priority": "urgent"})
    assert invalid.status_code == 422

def test_log_analysis_flags_error():
    response = client.post("/api/v1/logs/analyze", json={
        "lines": ["INFO startup complete", "ERROR database connection refused"]
    })
    assert response.status_code == 200
    assert response.json()["error_count"] == 1
    assert response.json()["findings"][0]["categories"] == ["database"]

def test_workflow_approval_and_audit_trail():
    incident = create_test_incident()
    workflow = client.post("/api/v1/workflows", json={
        "incident_id": incident.json()["id"],
        "title": "Restart affected service",
        "description": "Proposed recovery action; no command is executed."
    })
    assert workflow.status_code == 201
    workflow_id = workflow.json()["id"]
    approved = client.post(f"/api/v1/workflows/{workflow_id}/approve", json={"reviewer": "Test Reviewer"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert "No external action" in approved.json()["note"]
    duplicate = client.post(f"/api/v1/workflows/{workflow_id}/approve", json={"reviewer": "Test Reviewer"})
    assert duplicate.status_code == 409
    audit = client.get("/api/v1/audit")
    assert audit.status_code == 200
    assert any(event["action"] == "workflow.approved" for event in audit.json())

def test_workflow_rejection():
    incident = create_test_incident()
    workflow = client.post("/api/v1/workflows", json={
        "incident_id": incident.json()["id"], "title": "Scale worker pool"
    })
    rejected = client.post(f"/api/v1/workflows/{workflow.json()['id']}/reject", json={"reviewer": "Ops Reviewer"})
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

def test_incident_classifier_keyword_fallback():
    response = client.post("/api/v1/intelligence/classify", json={
        "text": "PostgreSQL database connection pool exhausted"
    })
    assert response.status_code == 200
    assert response.json()["category"] == "database"
    assert response.json()["method"] in ["transparent_keyword_fallback", "trained_tfidf_model"]

def test_related_incident_similarity():
    first = client.post("/api/v1/incidents", json={
        "title": "PostgreSQL database connection timeout",
        "description": "Connection pool exhausted during checkout",
        "category": "database", "priority": "high"
    })
    client.post("/api/v1/incidents", json={
        "title": "PostgreSQL database connection refused",
        "description": "Database pool unavailable for checkout",
        "category": "database", "priority": "medium"
    })
    response = client.get(f"/api/v1/incidents/{first.json()['id']}/related")
    assert response.status_code == 200
    assert response.json()["method"] == "TF-IDF cosine similarity"
    assert len(response.json()["results"]) >= 1

def test_root_cause_returns_evidence_hypotheses():
    incident = client.post("/api/v1/incidents", json={
        "title": "Database connection pool failure",
        "description": "Checkout cannot reach PostgreSQL",
        "category": "database", "priority": "critical"
    })
    response = client.post("/api/v1/intelligence/root-cause", json={
        "incident_id": incident.json()["id"],
        "lines": [
            "ERROR database connection refused",
            "ERROR database connection pool exhausted",
            "INFO health check completed"
        ]
    })
    assert response.status_code == 200
    assert response.json()["hypotheses"][0]["candidate_category"] == "database"
    assert "not verified root causes" in response.json()["disclaimer"]
