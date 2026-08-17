"""Role-based access control tests."""


def _register(client, email, role):
    return client.post("/api/auth/register", json={
        "email": email, "full_name": role.title(), "password": "Password123",
        "role_code": role,
    })


def test_analyst_cannot_access_admin(client):
    reg = _register(client, "analyst@rbac.com", "analyst").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    # Admin-only: audit logs
    resp = client.get("/api/admin/audit-logs", headers=headers)
    assert resp.status_code == 403
    # Users list
    resp = client.get("/api/users", headers=headers)
    assert resp.status_code == 403


def test_analyst_can_search_and_dashboard(client, auth_headers):
    reg = _register(client, "analyst2@rbac.com", "analyst").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.get("/api/analytics/dashboard", headers=headers)
    assert resp.status_code == 200
    resp = client.post("/api/search", json={"query": "test", "mode": "hybrid"}, headers=headers)
    assert resp.status_code == 200


def test_analyst_cannot_create_documents(client):
    reg = _register(client, "analyst3@rbac.com", "analyst").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.post("/api/documents/create", json={
        "title": "T", "content": "content", "category": "general",
    }, headers=headers)
    assert resp.status_code == 403


def test_knowledge_manager_can_create_documents(client):
    reg = _register(client, "km@rbac.com", "knowledge_manager").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.post("/api/documents/create", json={
        "title": "KM Doc", "content": "Some interesting enterprise content about Python and data science.",
        "category": "general",
    }, headers=headers)
    assert resp.status_code == 200


def test_ai_engineer_cannot_manage_users(client):
    reg = _register(client, "aie@rbac.com", "ai_engineer").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.post("/api/users", json={
        "email": "x@y.com", "full_name": "X", "password": "Password123",
    }, headers=headers)
    assert resp.status_code == 403


def test_ai_engineer_can_access_providers(client):
    reg = _register(client, "aie2@rbac.com", "ai_engineer").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.get("/api/ai/providers", headers=headers)
    assert resp.status_code == 200
