"""Knowledge graph & analytics tests."""

import time


def _seed_doc(client, headers, title, content):
    resp = client.post("/api/documents/create", json={
        "title": title, "content": content, "category": "general", "doc_type": "text",
    }, headers=headers)
    return resp.json()["id"]


def _wait_processed(client, headers):
    for _ in range(40):
        time.sleep(0.5)
        docs = client.get("/api/documents", headers=headers).json()["items"]
        if all(d["status"] == "processed" for d in docs):
            return


def test_graph_query(client, auth_headers):
    _seed_doc(client, auth_headers, "Graph Source Doc",
              "Project Atlas is led by James Rodriguez. The Engineering team works on Project Atlas "
              "using FastAPI and React. Sarah Mitchell leads the Cybersecurity department.")
    _wait_processed(client, auth_headers)
    resp = client.get("/api/graph/query?limit=200", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["stats"]["nodes"] >= 5
    assert data["stats"]["edges"] >= 1
    names = {n["label"] for n in data["nodes"]}
    assert "Project Atlas" in names
    assert "James Rodriguez" in names


def test_graph_entity_crud(client, auth_headers):
    resp = client.post("/api/graph/entities", json={
        "name": "Test Entity XYZ", "type": "technology", "description": "A test entity",
    }, headers=auth_headers)
    assert resp.status_code == 200
    eid = resp.json()["id"]

    resp = client.patch(f"/api/graph/entities/{eid}", json={"description": "updated"},
                        headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["description"] == "updated"

    resp = client.delete(f"/api/graph/entities/{eid}", headers=auth_headers)
    assert resp.status_code == 200


def test_graph_relationship_create(client, auth_headers):
    e1 = client.post("/api/graph/entities", json={"name": "Rel Src", "type": "person"},
                     headers=auth_headers).json()
    e2 = client.post("/api/graph/entities", json={"name": "Rel Tgt", "type": "project"},
                     headers=auth_headers).json()
    resp = client.post("/api/graph/relationships", json={
        "source_id": e1["id"], "target_id": e2["id"], "type": "works_on",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["type"] == "works_on"


def test_centrality(client, auth_headers):
    resp = client.get("/api/graph/centrality/degree?limit=5", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_communities(client, auth_headers):
    resp = client.get("/api/graph/communities?method=louvain", headers=auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_shortest_path(client, auth_headers):
    resp = client.get("/api/graph/path?source_id=1&target_id=2&max_depth=6", headers=auth_headers)
    assert resp.status_code == 200
    assert "found" in resp.json()
    assert "path" in resp.json()


def test_neighbors(client, auth_headers):
    resp = client.get("/api/graph/entities?limit=1", headers=auth_headers)
    ents = resp.json()
    if ents:
        resp = client.get(f"/api/graph/entities/{ents[0]['id']}/neighbors?depth=1",
                          headers=auth_headers)
        assert resp.status_code == 200
        assert "nodes" in resp.json()


def test_graph_stats(client, auth_headers):
    resp = client.get("/api/graph/stats", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    # The stats endpoint returns the stats dict directly
    assert "nodes" in data or "stats" in data
