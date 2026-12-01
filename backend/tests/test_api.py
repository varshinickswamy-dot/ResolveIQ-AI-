from fastapi.testclient import TestClient
from app.main import app
from app.security import create_access_token

client = TestClient(app, headers={"Authorization": f"Bearer {create_access_token('1')}"})
anonymous = TestClient(app)

def verified_login(email, password):
    challenge = anonymous.post("/api/v1/auth/token", data={"username": email, "password": password})
    if challenge.status_code != 200:
        return challenge
    payload = challenge.json()
    assert payload["requires_2fa"] is True
    return anonymous.post("/api/v1/auth/login/verify", json={
        "challenge_id": payload["challenge_id"], "code": payload["development_code"]
    })

def create_test_incident(priority="high"):
    return client.post("/api/v1/incidents", json={
        "title": "Payment API returning HTTP 503",
        "description": "Checkout intermittently fails",
        "category": "application",
        "priority": priority
    })

def test_health():
    response = anonymous.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_authentication_is_required():
    assert anonymous.get("/api/v1/incidents").status_code == 401
    assert anonymous.get("/api/v1/auth/me").status_code == 401

def test_login_and_current_user():
    response = verified_login("admin@test.local", "TestAdminPassword123!")
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = anonymous.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "admin"
    assert "hashed_password" not in me.json()

def test_admin_can_create_users_and_viewer_is_read_only():
    created = client.post("/api/v1/auth/users", json={
        "email": "viewer@example.test", "password": "ViewerStrongPassword123!", "role": "viewer"
    })
    assert created.status_code == 201
    assert any(user["email"] == "viewer@example.test" for user in client.get("/api/v1/auth/users").json())
    assert any(event["action"] == "user.created" for event in client.get("/api/v1/audit").json())
    viewer_token = verified_login("viewer@example.test", "ViewerStrongPassword123!").json()["access_token"]
    viewer = TestClient(app, headers={"Authorization": f"Bearer {viewer_token}"})
    assert viewer.get("/api/v1/incidents").status_code == 200
    assert viewer.post("/api/v1/incidents", json={"title":"Viewer cannot create","priority":"low"}).status_code == 403
    assert viewer.get("/api/v1/audit").status_code == 403
    assert viewer.get("/api/v1/auth/users").status_code == 403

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
    approved = client.post(f"/api/v1/workflows/{workflow_id}/approve", json={})
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["reviewer"] == "admin@test.local"
    assert "No external action" in approved.json()["note"]
    duplicate = client.post(f"/api/v1/workflows/{workflow_id}/approve", json={"reviewer": "Test Reviewer"})
    assert duplicate.status_code == 409
    audit = client.get("/api/v1/audit")
    assert audit.status_code == 200
    assert any(event["action"] == "workflow.approved" for event in audit.json())

def test_analyst_can_propose_but_not_approve_workflow():
    client.post("/api/v1/auth/users", json={
        "email": "analyst@example.test", "password": "AnalystStrongPassword123!", "role": "analyst"
    })
    token = verified_login("analyst@example.test", "AnalystStrongPassword123!").json()["access_token"]
    analyst = TestClient(app, headers={"Authorization": f"Bearer {token}"})
    incident = analyst.post("/api/v1/incidents", json={"title":"API issue for review","priority":"high"})
    workflow = analyst.post("/api/v1/workflows", json={"incident_id":incident.json()["id"],"title":"Review API service"})
    assert workflow.status_code == 201
    assert analyst.post(f"/api/v1/workflows/{workflow.json()['id']}/approve", json={}).status_code == 403

def test_workflow_rejection():
    incident = create_test_incident()
    workflow = client.post("/api/v1/workflows", json={
        "incident_id": incident.json()["id"], "title": "Scale worker pool"
    })
    rejected = client.post(f"/api/v1/workflows/{workflow.json()['id']}/reject", json={})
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
        "lines": ["ERROR database connection refused", "ERROR database connection pool exhausted",
                  "INFO health check completed"]
    })
    assert response.status_code == 200
    assert response.json()["hypotheses"][0]["candidate_category"] == "database"
    assert "not verified root causes" in response.json()["disclaimer"]

def test_workflow_requires_existing_incident():
    response = client.post("/api/v1/workflows", json={
        "incident_id": 999999, "title": "Do not allow orphan workflow"
    })
    assert response.status_code == 404


def test_refresh_token_rotation_rejects_reuse():
    login = verified_login("admin@test.local", "TestAdminPassword123!")
    assert login.status_code == 200
    original = login.json()["refresh_token"]
    rotated = anonymous.post("/api/v1/auth/refresh", json={"refresh_token": original})
    assert rotated.status_code == 200
    assert rotated.json()["access_token"]
    replacement = rotated.json()["refresh_token"]
    assert replacement != original
    reused = anonymous.post("/api/v1/auth/refresh", json={"refresh_token": original})
    assert reused.status_code == 401
    next_rotation = anonymous.post("/api/v1/auth/refresh", json={"refresh_token": replacement})
    assert next_rotation.status_code == 200

def test_logout_revokes_refresh_token():
    login = verified_login("admin@test.local", "TestAdminPassword123!")
    refresh_token = login.json()["refresh_token"]
    logged_out = anonymous.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert logged_out.status_code == 204
    after_logout = anonymous.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert after_logout.status_code == 401

def test_refresh_endpoint_rejects_access_token():
    access = verified_login("admin@test.local", "TestAdminPassword123!").json()["access_token"]
    response = anonymous.post("/api/v1/auth/refresh", json={"refresh_token": access})
    assert response.status_code == 401


def test_login_throttles_repeated_invalid_passwords():
    for _ in range(5):
        response = anonymous.post("/api/v1/auth/token", data={
            "username": "admin@test.local", "password": "WrongPassword123!"
        })
        assert response.status_code == 401
    locked = verified_login("admin@test.local", "TestAdminPassword123!")
    assert locked.status_code == 429
    assert int(locked.headers["Retry-After"]) > 0

def test_successful_login_clears_prior_failed_attempts():
    anonymous.post("/api/v1/auth/token", data={
        "username": "admin@test.local", "password": "WrongPassword123!"
    })
    success = verified_login("admin@test.local", "TestAdminPassword123!")
    assert success.status_code == 200


def test_password_change_requires_current_password_and_revokes_refresh_sessions():
    login = verified_login("admin@test.local", "TestAdminPassword123!")
    access = login.json()["access_token"]
    refresh = login.json()["refresh_token"]
    headers = {"Authorization": f"Bearer {access}"}
    invalid = anonymous.post("/api/v1/auth/change-password", headers=headers, json={
        "current_password": "WrongPassword123!", "new_password": "NewAdminPassword456!"
    })
    assert invalid.status_code == 400
    changed = anonymous.post("/api/v1/auth/change-password", headers=headers, json={
        "current_password": "TestAdminPassword123!", "new_password": "NewAdminPassword456!"
    })
    assert changed.status_code == 204
    old_login = verified_login("admin@test.local", "TestAdminPassword123!")
    assert old_login.status_code == 401
    new_login = verified_login("admin@test.local", "NewAdminPassword456!")
    assert new_login.status_code == 200
    assert anonymous.post("/api/v1/auth/refresh", json={"refresh_token": refresh}).status_code == 401


def test_sla_assessment_handles_breach_risk_and_resolved_incidents():
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from app.sla import assess_sla
    now = datetime.now(timezone.utc)
    breached = SimpleNamespace(id=1, title="Critical outage", priority="critical",
        status="investigating", created_at=now-timedelta(hours=2))
    at_risk = SimpleNamespace(id=2, title="High issue", priority="high",
        status="open", created_at=now-timedelta(hours=3, minutes=30))
    resolved = SimpleNamespace(id=3, title="Resolved", priority="critical",
        status="resolved", created_at=now-timedelta(hours=4))
    assert assess_sla(breached, now)["risk"] == "breached"
    assert assess_sla(at_risk, now)["risk"] == "at_risk"
    assert assess_sla(resolved, now)["risk"] == "not_applicable"

def test_sla_overview_endpoint_returns_targets_and_incident_items():
    incident = create_test_incident("critical")
    response = client.get("/api/v1/sla/overview")
    assert response.status_code == 200
    payload = response.json()
    assert payload["targets_hours"]["critical"] == 1
    assert payload["summary"]["active_incidents"] >= 1
    assert any(item["incident_id"] == incident.json()["id"] for item in payload["items"])
    assert "not an ML prediction" in payload["method"]


def test_public_registration_creates_viewer_and_admin_email_is_reserved():
    response = anonymous.post("/api/v1/auth/register/start", json={
        "full_name": "New Analyst", "email": "new-user@example.test",
        "password": "StrongPassword123!", "accept_terms": True,
    })
    assert response.status_code == 202
    reserved = anonymous.post("/api/v1/auth/register/start", json={
        "full_name": "Impersonator", "email": "admin@gmail.com",
        "password": "StrongPassword123!", "accept_terms": True,
    })
    assert reserved.status_code == 403


def test_login_requires_second_factor_before_tokens_are_issued():
    password_step = anonymous.post("/api/v1/auth/token", data={
        "username": "admin@test.local", "password": "TestAdminPassword123!"
    })
    assert password_step.status_code == 200
    payload = password_step.json()
    assert payload["requires_2fa"] is True
    assert "access_token" not in payload
    wrong = anonymous.post("/api/v1/auth/login/verify", json={
        "challenge_id": payload["challenge_id"], "code": "111111"
    })
    assert wrong.status_code == 400
    verified = anonymous.post("/api/v1/auth/login/verify", json={
        "challenge_id": payload["challenge_id"], "code": payload["development_code"]
    })
    assert verified.status_code == 200
    assert verified.json()["access_token"]


def test_registration_requires_terms_acceptance():
    response = anonymous.post("/api/v1/auth/register/start", json={
        "full_name": "New User", "email": "terms@example.test",
        "password": "StrongPassword123!", "accept_terms": False
    })
    assert response.status_code == 422


def test_admin_username_alias_and_non_admin_user_controls(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "admin_email", "admin@test.local")
    password_step = anonymous.post("/api/v1/auth/token", data={
        "username": "admin", "password": "TestAdminPassword123!"
    })
    assert password_step.status_code == 200
    assert password_step.json()["requires_2fa"] is True
    created = client.post("/api/v1/auth/users", json={
        "email": "controls@example.test", "password": "ControlsStrongPassword123!", "role": "analyst"
    })
    assert created.status_code == 201
    token = verified_login("controls@example.test", "ControlsStrongPassword123!").json()["access_token"]
    analyst = TestClient(app, headers={"Authorization": f"Bearer {token}"})
    user_id = created.json()["id"]
    assert analyst.patch(f"/api/v1/auth/users/{user_id}", json={"is_active": False}).status_code == 403
    assert analyst.delete(f"/api/v1/auth/users/{user_id}").status_code == 403
    assert analyst.get("/api/v1/audit").status_code == 403
    assert client.patch(f"/api/v1/auth/users/{user_id}", json={"role": "viewer"}).status_code == 200
    assert client.patch(f"/api/v1/auth/users/{user_id}", json={"is_active": False}).json()["is_active"] is False
    assert client.delete(f"/api/v1/auth/users/{user_id}").status_code == 204
