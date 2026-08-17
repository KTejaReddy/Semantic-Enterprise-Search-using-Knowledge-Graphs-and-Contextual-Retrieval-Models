"""Recommendation engine.

Recommends documents/entities to a user based on:
  - their search history topics
  - documents they recently interacted with
  - knowledge-graph neighborhoods of their interest entities
"""

import logging
import re
from collections import Counter
from typing import Any, Dict, List, Optional

from app.models.system import Recommendation
from app.repositories.document_repo import DocumentRepository
from app.repositories.graph_repo import EntityRepository
from app.repositories.system_repo import RecommendationRepository, SearchHistoryRepository
from app.services.search_service import search_service

logger = logging.getLogger(__name__)


class RecommendationService:
    def for_user(self, db, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        search_repo = SearchHistoryRepository(db)
        doc_repo = DocumentRepository(db)
        history = search_repo.for_user(user_id, limit=30)

        # Interest keywords from search history
        interest = Counter()
        for h in history:
            for tok in search_service._tokenize(h.query):
                interest[tok] += 1
        interest_words = {w for w, _ in interest.most_common(20)}

        candidates: List[Dict[str, Any]] = []
        docs = doc_repo.search_meta(limit=300)
        for d in docs:
            if not d.content or d.status != "processed":
                continue
            tokens = set(search_service._tokenize(d.title + " " + d.content[:4000]))
            overlap = len(tokens & interest_words)
            if overlap == 0:
                continue
            rec = Recommendation(
                user_id=user_id,
                document_id=d.id,
                reason="Matches your recent search interests",
                score=min(0.99, overlap * 0.15 + len(d.entities) * 0.02),
            )
            candidates.append(rec)

        # Entity-graph based candidates
        ent_repo = EntityRepository(db)
        for e in ent_repo.top(15):
            docs_of = [d.id for d in e.documents if d.status == "processed"]
            for did in docs_of[:3]:
                if any(c.document_id == did for c in candidates):
                    continue
                rec = Recommendation(
                    user_id=user_id,
                    entity_id=e.id,
                    document_id=did,
                    reason=f"Related to top entity '{e.name}' in the knowledge graph",
                    score=0.6 + e.confidence * 0.2,
                )
                candidates.append(rec)

        candidates.sort(key=lambda r: -r.score)
        keep = candidates[:limit]
        for r in keep:
            db.add(r)
        db.commit()

        result = []
        for r in keep:
            doc = doc_repo.get(r.document_id) if r.document_id else None
            result.append({
                "id": r.id,
                "document_id": r.document_id,
                "entity_id": r.entity_id,
                "title": doc.title if doc else (ent_repo.get(r.entity_id).name if r.entity_id else ""),
                "category": doc.category if doc else "",
                "doc_type": doc.doc_type if doc else "",
                "reason": r.reason,
                "score": r.score,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            })
        return result

    def dismiss(self, db, rec_id: int, user_id: int) -> None:
        repo = RecommendationRepository(db)
        rec = repo.get(rec_id)
        if rec and rec.user_id == user_id:
            rec.is_dismissed = True
            db.commit()


recommendation_service = RecommendationService()
