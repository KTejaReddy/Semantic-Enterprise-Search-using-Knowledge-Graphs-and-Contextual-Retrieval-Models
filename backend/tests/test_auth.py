"""Authentication & authorization tests."""


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_login_success(client):
    resp = client.post("/api/auth/login", json={
        "email": "admin@enterprise.com",
        "password": "Admin@12345",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["user"]["role"]["code"] == "admin"


def test_login_wrong_password(client):
    resp = client.post("/api/auth/login", json={
        "email": "admin@enterprise.com",
        "password": "wrong-password",
    })
    assert resp.status_code == 401


def test_me_requires_auth(client):
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


def test_me_with_token(client, auth_headers):
    resp = client.get("/api/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "admin@enterprise.com"


def test_register_and_login(client):
    resp = client.post("/api/auth/register", json={
        "email": "new.user@test.com",
        "full_name": "New User",
        "password": "Password123",
        "role_code": "analyst",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["user"]["role"]["code"] == "analyst"

    resp = client.post("/api/auth/login", json={
        "email": "new.user@test.com",
        "password": "Password123",
    })
    assert resp.status_code == 200


def test_register_duplicate(client):
    client.post("/api/auth/register", json={
        "email": "dup@test.com", "full_name": "Dup", "password": "Password123",
    })
    resp = client.post("/api/auth/register", json={
        "email": "dup@test.com", "full_name": "Dup2", "password": "Password123",
    })
    assert resp.status_code == 409


def test_refresh_token(client):
    login = client.post("/api/auth/login", json={
        "email": "admin@enterprise.com", "password": "Admin@12345",
    }).json()
    resp = client.post("/api/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_change_password_flow(client, auth_headers):
    client.post("/api/auth/register", json={
        "email": "pw.user@test.com", "full_name": "PW", "password": "Password123",
    })
    login = client.post("/api/auth/login", json={
        "email": "pw.user@test.com", "password": "Password123",
    }).json()
    headers = {"Authorization": f"Bearer {login['access_token']}"}
    resp = client.post("/api/auth/change-password", json={
        "current_password": "Password123", "new_password": "NewPassword456",
    }, headers=headers)
    assert resp.status_code == 200
    # Old password no longer works
    resp = client.post("/api/auth/login", json={
        "email": "pw.user@test.com", "password": "Password123",
    })
    assert resp.status_code == 401
