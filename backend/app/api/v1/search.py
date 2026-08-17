"""Semantic search & hybrid retrieval routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.system import SearchHistory
from app.models.user import User
from app.repositories.system_repo import SearchHistoryRepository
from app.schemas.search import SearchRequest, SearchResponse
from app.services.search_service import search_service

router = APIRouter(prefix="/search", tags=["search"])


@router.post("", response_model=SearchResponse)
def search(
    body: SearchRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = search_service.search(
        db,
        body.query,
        mode=body.mode,
        limit=body.limit,
        offset=body.offset,
        categories=body.categories or None,
        doc_types=body.doc_types or None,
        expand_context=body.expand_context,
        explain=body.explain,
        user_id=user.id,
    )
    # Record history (best-effort)
    try:
        db.add(SearchHistory(
            user_id=user.id, query=body.query, mode=body.mode,
            result_count=result["total"], latency_ms=result["latency_ms"],
        ))
        db.commit()
    except Exception:
        db.rollback()
    return result


@router.post("/entities")
def search_entities(body: dict, limit: int = Query(10, ge=1, le=100),
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = (body.get("query") or "").strip()
    return search_service.search_entities(db, q, limit)


@router.get("/history")
def search_history(limit: int = Query(30, ge=1, le=200),
                   db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [h.to_dict() for h in SearchHistoryRepository(db).for_user(user.id, limit)]


@router.get("/suggest")
def suggest(q: str, limit: int = Query(8, ge=1, le=20),
            db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.repositories.graph_repo import EntityRepository
    from app.repositories.document_repo import DocumentRepository
    ents = EntityRepository(db).search(q, limit=limit)
    docs = DocumentRepository(db).search_meta(q=q, limit=limit)
    return {
        "entities": [{"id": e.id, "label": e.name, "type": e.type, "kind": "entity"} for e in ents],
        "documents": [{"id": d.id, "label": d.title, "type": d.doc_type, "kind": "document"} for d in docs],
    }
