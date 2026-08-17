"""AI integrations tests: providers, prompts, assistant."""

import time


def _seed_doc(client, headers, content):
    resp = client.post("/api/documents/create", json={
        "title": "AI Test Doc", "content": content, "category": "general", "doc_type": "text",
    }, headers=headers)
    return resp.json()["id"]


def test_provider_crud_and_encryption(client, auth_headers):
    resp = client.post("/api/ai/providers", json={
        "name": "Test OpenAI", "provider_type": "openai",
        "api_key": "sk-secret-1234567890abcdef", "is_default": True,
    }, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    pid = data["id"]
    assert data["api_key_masked"]  # masked, not plain
    assert "sk-secret" not in str(data)  # plaintext never returned

    resp = client.get("/api/ai/providers", headers=auth_headers)
    assert resp.status_code == 200
    assert any(p["id"] == pid for p in resp.json())

    resp = client.patch(f"/api/ai/providers/{pid}", json={"is_active": False}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False

    resp = client.delete(f"/api/ai/providers/{pid}", headers=auth_headers)
    assert resp.status_code == 200


def test_provider_types_endpoint(client, auth_headers):
    resp = client.get("/api/ai/providers/types", headers=auth_headers)
    assert resp.status_code == 200
    types = {t["type"] for t in resp.json()}
    assert "openai" in types
    assert "claude" in types
    assert "ollama" in types


def test_prompt_crud_and_run_fallback(client, auth_headers):
    resp = client.post("/api/ai/prompts", json={
        "name": "Test Prompt", "purpose": "qa",
        "template": "Answer this: {question}",
        "variables": ["question"], "is_public": True,
    }, headers=auth_headers)
    assert resp.status_code == 200
    pid = resp.json()["id"]

    resp = client.get("/api/ai/prompts", headers=auth_headers)
    assert resp.status_code == 200
    assert any(p["id"] == pid for p in resp.json())

    resp = client.patch(f"/api/ai/prompts/{pid}", json={"name": "Renamed"}, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["name"] == "Renamed"

    resp = client.delete(f"/api/ai/prompts/{pid}", headers=auth_headers)
    assert resp.status_code == 200


def test_assistant_ask_fallback(client, auth_headers):
    _seed_doc(client, auth_headers,
              "Project Atlas is an AI knowledge platform using knowledge graphs and retrieval models.")
    for _ in range(40):
        time.sleep(0.5)
        docs = client.get("/api/documents", headers=auth_headers).json()["items"]
        if all(d["status"] == "processed" for d in docs):
            break
    resp = client.post("/api/assistant/ask", json={
        "question": "What is Project Atlas?", "mode": "hybrid", "top_k": 3,
    }, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["answer"]
    assert data["confidence"] > 0
    assert isinstance(data["citations"], list)
    assert data["provider"]  # "local" fallback when no provider key configured


def test_assistant_summarize(client, auth_headers):
    doc_id = _seed_doc(client, auth_headers,
                       "This document describes the enterprise cybersecurity policy. "
                       "It covers access control, incident response, and encryption standards. "
                       "All employees must comply with the guidelines and report incidents promptly.")
    for _ in range(40):
        time.sleep(0.5)
        d = client.get(f"/api/documents/{doc_id}", headers=auth_headers).json()
        if d["status"] in ("processed", "failed"):
            break
    resp = client.post("/api/assistant/summarize", json={
        "document_id": doc_id, "style": "concise",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["summary"]


def test_extract_endpoint(client, auth_headers):
    doc_id = _seed_doc(client, auth_headers,
                       "Sarah Mitchell leads the Cybersecurity department. Project Atlas uses FastAPI.")
    for _ in range(40):
        time.sleep(0.5)
        d = client.get(f"/api/documents/{doc_id}", headers=auth_headers).json()
        if d["status"] in ("processed", "failed"):
            break
    resp = client.post("/api/assistant/extract", json={
        "document_id": doc_id, "method": "rules",
    }, headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["entity_count"] > 0
    assert data["relationship_count"] >= 0
