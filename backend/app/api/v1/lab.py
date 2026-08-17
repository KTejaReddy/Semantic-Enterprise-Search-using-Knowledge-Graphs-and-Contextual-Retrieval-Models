"""Knowledge Graph Lab & Trainer Mode routes.

Trainer Mode exposes the workflow engine, rule engine, and a document
training/evaluation harness. The Lab exposes graph experiments.
"""

import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.db.session import get_db
from app.models.user import User
from app.repositories.document_repo import DocumentRepository
from app.services.workflow_service import rule_engine, workflow_engine

router = APIRouter(prefix="/lab", tags=["lab"])


@router.get("/workflows")
def list_workflows(user: User = Depends(get_current_user)):
    return workflow_engine.list()


@router.post("/workflows/{name}/run")
def run_workflow(name: str, body: dict, db: Session = Depends(get_db),
                 user: User = Depends(require_permission("lab.write"))):
    ctx = {"user_id": user.id, **(body.get("ctx", {}))}
    start = time.monotonic()
    result = workflow_engine.run(name, ctx)
    result["latency_ms"] = int((time.monotonic() - start) * 1000)
    return result


@router.get("/rules")
def list_rules(user: User = Depends(get_current_user)):
    return rule_engine.to_dict()


@router.post("/rules/evaluate")
def evaluate_rules(body: dict, user: User = Depends(get_current_user)):
    ctx = body.get("ctx", {})
    matches = rule_engine.evaluate(ctx)
    return {"matches": [r.to_dict() for r in matches]}


@router.post("/train")
def train_document(body: dict, db: Session = Depends(get_db),
                   user: User = Depends(require_permission("lab.write"))):
    """Re-extract a document with the requested method and report the outcome."""
    from app.services.document_service import document_service
    doc_id = int(body.get("document_id", 0))
    method = body.get("method", "rules")
    doc = DocumentRepository(db).get_or_404(doc_id)
    doc.status = "processing"
    db.commit()
    document_service.process_document(doc_id, user_id=user.id, method=method)
    db.refresh(doc)
    return {
        "document_id": doc.id,
        "title": doc.title,
        "status": doc.status,
        "entities": len(doc.entities),
        "chunks": len(doc.chunks),
        "method": method,
    }


@router.post("/evaluate")
def evaluate_retrieval(body: dict, db: Session = Depends(get_db),
                       user: User = Depends(get_current_user)):
    """Evaluate retrieval on a small query set (Lab experiment)."""
    from app.services.search_service import search_service
    queries = body.get("queries", [])
    if not queries:
        return {"error": "Provide a list of queries"}
    results = []
    for q in queries:
        start = time.monotonic()
        r = search_service.search(db, q.get("query", ""), mode="hybrid", limit=5, explain=False)
        results.append({
            "query": q.get("query", ""),
            "expected": q.get("expected", []),
            "latency_ms": int((time.monotonic() - start) * 1000),
            "hits": [x["document_id"] for x in r["results"]],
            "total": r["total"],
        })
    return {"results": results}


@router.post("/experiments")
def run_experiment(body: dict, db: Session = Depends(get_db),
                   user: User = Depends(require_permission("lab.write"))):
    """Run a graph experiment: centrality + communities + shortest path probe."""
    from app.services.graph_service import graph_service
    experiment_type = body.get("type", "graph_probe")
    out: Dict[str, Any] = {"experiment": experiment_type, "ran_at": time.time()}
    if experiment_type == "centrality":
        out["data"] = graph_service.centrality(db, body.get("metric", "pagerank"), 15)
    elif experiment_type == "communities":
        out["data"] = graph_service.communities(db, body.get("method", "louvain"))
    elif experiment_type == "path_probe":
        out["data"] = graph_service.shortest_path(db, int(body.get("source", 0)), int(body.get("target", 0)), 6)
    return out
