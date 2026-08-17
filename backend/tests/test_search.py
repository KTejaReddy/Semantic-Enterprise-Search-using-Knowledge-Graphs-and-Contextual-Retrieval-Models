"""Hybrid retrieval engine tests."""

import time


def _seed_doc(client, headers, title, content, category="general"):
    resp = client.post("/api/documents/create", json={
        "title": title, "content": content, "category": category, "doc_type": "text",
    }, headers=headers)
    assert resp.status_code == 200
    return resp.json()["id"]


def test_search_modes(client, auth_headers):
    _seed_doc(client, auth_headers, "Search Alpha",
              "Project Atlas uses FastAPI, React and PostgreSQL for the enterprise knowledge platform.")
    _seed_doc(client, auth_headers, "Search Beta",
              "The Human Resources department defines the remote work policy for employees.")
    for _ in range(40):
        time.sleep(0.5)
        resp = client.get("/api/documents", headers=auth_headers)
        docs = resp.json()["items"]
        if all(d["status"] == "processed" for d in docs):
            break

    for mode in ("hybrid", "keyword", "semantic", "graph"):
        resp = client.post("/api/search", json={"query": "Project Atlas", "mode": mode, "limit": 5},
                           headers=auth_headers)
        assert resp.status_code == 200, f"{mode}: {resp.text}"
        data = resp.json()
        assert "results" in data
        assert data["total"] >= 1
        assert data["latency_ms"] >= 0


def test_search_relevance_ranked(client, auth_headers):
    id_a = _seed_doc(client, auth_headers, "Cybersecurity Policy Doc",
                     "The Cybersecurity department enforces the Enterprise Cybersecurity Policy for access control and incident response.")
    id_b = _seed_doc(client, auth_headers, "Marketing Notes",
                     "The Marketing team plans campaigns for the product launch event next quarter.")
    for _ in range(40):
        time.sleep(0.5)
        resp = client.get("/api/documents", headers=auth_headers)
        if all(d["status"] == "processed" for d in resp.json()["items"]):
            break
    resp = client.post("/api/search", json={"query": "cybersecurity policy", "mode": "hybrid", "limit": 5},
                       headers=auth_headers)
    results = resp.json()["results"]
    assert results[0]["document_id"] == id_a
    assert results[0]["matched_by"]  # non-empty matched signals


def test_search_entities_endpoint(client, auth_headers):
    resp = client.post("/api/search/entities", json={"query": "Cybersecurity"},
                       headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_search_history(client, auth_headers):
    client.post("/api/search", json={"query": "history query test", "mode": "hybrid"},
                headers=auth_headers)
    resp = client.get("/api/search/history", headers=auth_headers)
    assert resp.status_code == 200
    assert any(h["query"] == "history query test" for h in resp.json())


def test_suggest(client, auth_headers):
    resp = client.get("/api/search/suggest?q=Atlas", headers=auth_headers)
    assert resp.status_code == 200
    assert "entities" in resp.json()
    assert "documents" in resp.json()
