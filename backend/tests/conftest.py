"""Pytest fixtures — isolated in-memory SQLite DB per test session."""

import os
import tempfile
from pathlib import Path

os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("VECTOR_BACKEND", "numpy")
os.environ.setdefault("EMBEDDING_MODEL", "local")
os.environ.setdefault("SEED_DEMO_DATA", "false")
os.environ.setdefault("CREATE_ADMIN_ON_START", "false")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")

import pytest
from fastapi.testclient import TestClient

# Create a temp data dir BEFORE importing app modules (config reads env at import).
_TMP = tempfile.mkdtemp(prefix="ses_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP}/test.db"
os.environ["UPLOAD_DIR"] = str(Path(_TMP) / "uploads")
os.environ["ENCRYPTION_KEY"] = "test-encryption-key-0123456789abcdef-0123456789"

from app.db.session import Base, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _init_test_db():
    init_db()
    # Seed roles & admin for tests
    from app.db.session import SessionLocal
    from app.seed import ensure_roles, ensure_admin
    db = SessionLocal()
    try:
        from app.core.config import settings
        settings.CREATE_ADMIN_ON_START = True
        ensure_roles(db)
        ensure_admin(db)
        db.commit()
    finally:
        db.close()
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def admin_token(client):
    resp = client.post("/api/auth/login", json={
        "email": "admin@enterprise.com",
        "password": "Admin@12345",
    })
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


@pytest.fixture()
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}
