"""System module tests."""

import time


def test_analytics_dashboard(client, auth_headers):
    resp = client.get("/api/analytics/dashboard?days=30", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "summary" in data
    assert "charts" in data
    assert "documents" in data["summary"]
    assert "entities" in data["summary"]
    assert "documents_by_day" in data["charts"]


def test_reports_crud(client, auth_headers):
    resp = client.post("/api/analytics/reports", json={
        "title": "Knowledge Audit Report", "report_type": "knowledge",
        "description": "Monthly audit", "config": {"days": 30},
    }, headers=auth_headers)
    assert resp.status_code == 200
    rid = resp.json()["id"]

    resp = client.get("/api/analytics/reports", headers=auth_headers)
    assert resp.status_code == 200
    assert any(r["id"] == rid for r in resp.json())

    resp = client.get(f"/api/analytics/reports/{rid}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]

    resp = client.delete(f"/api/analytics/reports/{rid}", headers=auth_headers)
    assert resp.status_code == 200


def test_notifications_flow(client, auth_headers):
    resp = client.get("/api/system/notifications", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.get("/api/system/notifications/unread-count", headers=auth_headers)
    assert resp.status_code == 200
    assert "count" in resp.json()
    resp = client.post("/api/system/notifications/mark-read", json={"all": True},
                       headers=auth_headers)
    assert resp.status_code == 200


def test_settings(client, auth_headers):
    resp = client.get("/api/system/settings", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.put("/api/system/settings", json={
        "retrieval.default_mode": {"value": "hybrid"},
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert "updated" in resp.json()


def test_recommendations(client, auth_headers):
    resp = client.get("/api/system/recommendations", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_timeline(client, auth_headers):
    resp = client.get("/api/system/timeline", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_collaboration(client, auth_headers):
    resp = client.post("/api/system/collaboration/spaces", json={
        "name": "Security Team", "description": "Shared space",
    }, headers=auth_headers)
    assert resp.status_code == 200
    sid = resp.json()["id"]

    resp = client.post(f"/api/system/collaboration/spaces/{sid}/messages", json={
        "content": "Hello team!",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["content"] == "Hello team!"

    resp = client.get(f"/api/system/collaboration/spaces/{sid}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["message_count"] >= 1


def test_admin_endpoints(client, auth_headers):
    resp = client.get("/api/admin/stats?days=30", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.get("/api/admin/audit-logs", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.get("/api/admin/jobs", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.get("/api/admin/health/system", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_lab_endpoints(client, auth_headers):
    resp = client.get("/api/lab/workflows", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.get("/api/lab/rules", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.post("/api/lab/rules/evaluate", json={"ctx": {"file_size": 100}},
                       headers=auth_headers)
    assert resp.status_code == 200
    resp = client.post("/api/lab/experiments", json={"type": "centrality"},
                       headers=auth_headers)
    assert resp.status_code == 200


def test_security_encryption_roundtrip():
    from app.core.security import decrypt_secret, encrypt_secret, mask_secret
    secret = "sk-super-secret-value-12345"
    token = encrypt_secret(secret)
    assert token != secret
    assert decrypt_secret(token) == secret
    masked = mask_secret(secret)
    assert "12345" not in masked  # last-4 visible by design; ensure middle hidden
    assert "super" not in masked
