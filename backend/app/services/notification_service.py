"""Notification and audit logging services."""

import json
import logging
from typing import Any, Dict, List, Optional

from app.core.events import DomainEvent, event_bus
from app.models.system import AuditLog, Notification
from app.repositories.system_repo import AuditLogRepository, NotificationRepository

logger = logging.getLogger(__name__)


class NotificationService:
    def notify(self, db, user_id: int, title: str, message: str = "",
               category: str = "system", link: str = "") -> Notification:
        n = Notification(user_id=user_id, title=title, message=message, category=category, link=link)
        db.add(n)
        db.commit()
        return n

    def notify_users(self, db, user_ids: List[int], title: str, message: str = "",
                     category: str = "system", link: str = "") -> List[Notification]:
        out = []
        for uid in user_ids:
            n = Notification(user_id=uid, title=title, message=message, category=category, link=link)
            db.add(n)
            out.append(n)
        db.commit()
        return out


class AuditService:
    def log(self, db, user_id: Optional[int], user_email: str, action: str,
            resource_type: str = "", resource_id: str = "", details: Optional[Dict[str, Any]] = None,
            ip: str = "", user_agent: str = "", status: str = "success") -> AuditLog:
        a = AuditLog(
            user_id=user_id,
            user_email=user_email or "",
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else "",
            details=json.dumps(details or {}),
            ip_address=ip,
            user_agent=user_agent[:255],
            status=status,
        )
        db.add(a)
        db.commit()
        return a


def register_event_handlers() -> None:
    """Subscribe domain handlers from the module registry."""
    from app.services.document_service import document_service

    def _on_document_processed(event: DomainEvent) -> None:
        try:
            from app.db.session import SessionLocal
            db = SessionLocal()
            try:
                doc_id = event.payload.get("document_id")
                title = event.payload.get("title", "Document")
                user_id = event.payload.get("user_id")
                if user_id:
                    NotificationService().notify(
                        db, user_id,
                        "Document processed",
                        f"'{title}' has been indexed and added to the knowledge graph.",
                        "document", f"/documents/{doc_id}",
                    )
            finally:
                db.close()
        except Exception:
            logger.exception("Notification handler failed")

    event_bus.register("document.processed", _on_document_processed)


notification_service = NotificationService()
audit_service = AuditService()
