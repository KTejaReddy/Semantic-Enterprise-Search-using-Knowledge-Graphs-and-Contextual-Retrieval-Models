"""Analytics service — platform metrics & chart data."""

import json
import logging
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select

from app.models.ai import InferenceLog
from app.models.document import Document
from app.models.graph import Entity, Relationship
from app.models.system import AuditLog, Notification, SearchHistory, TaskJob
from app.models.user import User as UserModel
from app.repositories.document_repo import DocumentRepository
from app.repositories.graph_repo import EntityRepository, RelationshipRepository
from app.repositories.system_repo import AuditLogRepository, SearchHistoryRepository, TaskJobRepository

logger = logging.getLogger(__name__)


class AnalyticsService:
    def dashboard(self, db, days: int = 30) -> Dict[str, Any]:
        doc_repo = DocumentRepository(db)
        ent_repo = EntityRepository(db)
        rel_repo = RelationshipRepository(db)
        audit_repo = AuditLogRepository(db)
        search_repo = SearchHistoryRepository(db)
        task_repo = TaskJobRepository(db)

        docs = doc_repo.search_meta(limit=10000)
        now = datetime.utcnow()
        since = now - timedelta(days=days)

        # Summary metrics
        recent_docs = [d for d in docs if d.created_at and d.created_at >= since]
        processed = [d for d in docs if d.status == "processed"]
        total_users = self._count(db, UserModel)
        entity_count = ent_repo.count()
        rel_count = rel_repo.count()
        search_count = len(search_repo.recent_global(limit=5000))
        recent_search = [s for s in search_repo.recent_global(5000) if s.created_at and s.created_at >= since]
        audit_actions = audit_repo.recent(limit=1000)

        # Token usage
        total_tokens = db.scalar(select(func.coalesce(func.sum(InferenceLog.total_tokens), 0))) or 0

        summary = {
            "documents": len(docs),
            "documents_processed": len(processed),
            "documents_this_period": len(recent_docs),
            "entities": entity_count,
            "relationships": rel_count,
            "users": total_users,
            "searches": len(recent_search),
            "total_searches": search_count,
            "audit_events": len(audit_actions),
            "tokens_used": total_tokens,
            "categories": len(set(d.category for d in docs)),
            "processing_rate": round(len(processed) / max(len(docs), 1) * 100, 1),
        }

        # Charts
        doc_by_day = self._count_by_day(docs, since, lambda d: d.created_at)
        search_by_day = self._count_by_day(recent_search, since, lambda s: s.created_at)
        upload_by_category = Counter(d.category or "general" for d in docs)
        doc_by_type = Counter(d.doc_type or "text" for d in docs)
        status_dist = Counter(d.status for d in docs)

        entity_type_dist = {t["type"]: t["count"] for t in ent_repo.types_with_counts()}
        rel_type_dist = {t["type"]: t["count"] for t in rel_repo.type_counts()}

        charts = {
            "documents_by_day": [{"date": d.strftime("%Y-%m-%d"), "count": c} for d, c in sorted(doc_by_day.items())],
            "searches_by_day": [{"date": d.strftime("%Y-%m-%d"), "count": c} for d, c in sorted(search_by_day.items())],
            "documents_by_category": [{"name": k, "value": v} for k, v in upload_by_category.most_common(12)],
            "documents_by_type": [{"name": k, "value": v} for k, v in doc_by_type.most_common(10)],
            "document_status": [{"name": k, "value": v} for k, v in status_dist.items()],
            "entity_types": [{"name": k, "value": v} for k, v in entity_type_dist.items()],
            "relationship_types": [{"name": k, "value": v} for k, v in rel_type_dist.items()],
        }

        # Top documents (by entity coverage + recency)
        doc_scores = []
        for d in processed[:200]:
            score = len(d.entities) * 2 + len(d.chunks) * 0.2 + (d.created_at.timestamp() / 1e9 if d.created_at else 0)
            doc_scores.append({"id": d.id, "title": d.title, "score": round(score, 2),
                               "category": d.category, "doc_type": d.doc_type,
                               "chunk_count": len(d.chunks), "entity_count": len(d.entities),
                               "created_at": d.created_at.isoformat() if d.created_at else None})
        doc_scores.sort(key=lambda x: -x["score"])

        # Top entities
        top_entities = [
            {"id": e.id, "name": e.name, "type": e.type, "source_count": e.source_count, "degree": e.degree}
            for e in ent_repo.top(10)
        ]

        # Activity stream
        activity = self._activity_stream(db, days)

        return {
            "summary": summary,
            "charts": charts,
            "top_documents": doc_scores[:10],
            "top_entities": top_entities,
            "activity": activity,
        }

    def _activity_stream(self, db, days: int, limit: int = 30) -> List[Dict[str, Any]]:
        audit = AuditLogRepository(db).recent(limit=limit, days=days)
        stream = []
        for a in audit:
            stream.append({
                "type": "audit",
                "action": a.action,
                "resource": a.resource_type,
                "user": a.user_email,
                "details": a.details,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            })
        # Recent jobs
        for j in TaskJobRepository(db).recent(limit=10):
            stream.append({
                "type": "job",
                "action": j.task_name,
                "resource": "pipeline",
                "user": "",
                "details": {"status": j.status, "progress": j.progress},
                "created_at": j.updated_at.isoformat() if j.updated_at else None,
            })
        stream.sort(key=lambda x: x["created_at"] or "", reverse=True)
        return stream[:limit]

    def _count(self, db, model) -> int:
        return db.scalar(select(func.count()).select_from(model)) or 0

    def _count_by_day(self, items, since, getter) -> Dict[datetime, int]:
        counts: Dict[datetime, int] = defaultdict(int)
        for item in items:
            dt = getter(item)
            if dt and dt >= since:
                counts[dt.date()] += 1
        # Fill gaps
        result = {}
        current = since.date()
        end = datetime.utcnow().date()
        while current <= end:
            result[current] = counts.get(current, 0)
            current += timedelta(days=1)
        return result

    # ------------------------------------------------------------------
    def reports_data(self, db, report_type: str, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        config = config or {}
        data = self.dashboard(db, days=int(config.get("days", 30)))
        return data


analytics_service = AnalyticsService()
