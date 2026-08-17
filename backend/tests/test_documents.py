"""Document lifecycle tests: create, process, read, version, delete."""

import time


def test_create_and_process_document(client, auth_headers):
    content = (
        "Project Atlas is led by James Rodriguez. Maria Santos leads the Machine Learning team "
        "using FAISS and BGE embeddings. The Cybersecurity department reviews infrastructure "
        "changes and follows the Enterprise Cybersecurity Policy."
    )
    resp = client.post("/api/documents/create", json={
        "title": "Pipeline Test Doc",
        "content": content,
        "category": "project",
        "doc_type": "text",
        "author": "Test",
    }, headers=auth_headers)
    assert resp.status_code == 200
    doc = resp.json()
    assert doc["title"] == "Pipeline Test Doc"
    assert doc["status"] in ("uploaded", "processing", "processed")

    # Wait for async processing
    for _ in range(40):
        time.sleep(0.5)
        d = client.get(f"/api/documents/{doc['id']}", headers=auth_headers).json()
        if d["status"] == "processed":
            break
    assert d["status"] == "processed"
    assert d["chunk_count"] > 0
    assert d["entity_count"] > 0


def test_list_documents(client, auth_headers):
    resp = client.get("/api/documents", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
    assert data["page"] == 1


def test_document_filters_endpoint(client, auth_headers):
    resp = client.get("/api/documents/filters", headers=auth_headers)
    assert resp.status_code == 200
    assert "categories" in resp.json()
    assert "types" in resp.json()


def test_get_missing_document_404(client, auth_headers):
    resp = client.get("/api/documents/999999", headers=auth_headers)
    assert resp.status_code == 404


def test_update_document(client, auth_headers):
    resp = client.post("/api/documents/create", json={
        "title": "Update Me", "content": "content here", "category": "general",
    }, headers=auth_headers)
    doc_id = resp.json()["id"]
    resp = client.patch(f"/api/documents/{doc_id}", json={"title": "Updated Title"},
                        headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated Title"


def test_delete_document(client, auth_headers):
    resp = client.post("/api/documents/create", json={
        "title": "Delete Me", "content": "content", "category": "general",
    }, headers=auth_headers)
    doc_id = resp.json()["id"]
    resp = client.delete(f"/api/documents/{doc_id}", headers=auth_headers)
    assert resp.status_code == 200
    resp = client.get(f"/api/documents/{doc_id}", headers=auth_headers)
    assert resp.status_code == 200  # soft delete: still fetchable
    assert resp.json()["title"] == "Delete Me"


def test_upload_file(client, auth_headers):
    resp = client.post(
        "/api/documents/upload",
        files={"file": ("sample.txt", b"Project Atlas uses FastAPI and React. James Rodriguez leads it.", "text/plain")},
        data={"category": "general"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["file_name"] == "sample.txt"
    assert resp.json()["doc_type"] == "txt"


def test_version_history(client, auth_headers):
    resp = client.post("/api/documents/create", json={
        "title": "Versioned Doc", "content": "version one content", "category": "general",
    }, headers=auth_headers)
    doc_id = resp.json()["id"]
    # Wait for processing to finish so versioning is clean
    for _ in range(40):
        time.sleep(0.5)
        d = client.get(f"/api/documents/{doc_id}", headers=auth_headers).json()
        if d["status"] in ("processed", "failed"):
            break
    resp = client.post(f"/api/documents/{doc_id}/versions", json={
        "content": "version two content, changed significantly",
        "change_summary": "Major rewrite",
    }, headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["version_number"] == 1
    resp = client.get(f"/api/documents/{doc_id}/versions", headers=auth_headers)
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
