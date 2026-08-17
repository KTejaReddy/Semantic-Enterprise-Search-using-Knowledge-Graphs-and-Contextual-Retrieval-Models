"""System repositories."""

import json
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.system import (
    AuditLog, CollaborationSpace, KnowledgeTimelineEvent, Message, Notification,
    Recommendation, Report, SearchHistory, Setting, TaskJob
)
from app.repositories.base import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, db: Session):
        super().__init__(db, AuditLog)

    def recent(self, limit: int = 100, action: str = "", user_id: Optional[int] = None,
               days: int = 30) -> List[AuditLog]:
        stmt = select(AuditLog).where(
            AuditLog.created_at >= datetime.utcnow() - timedelta(days=days)
        ).order_by(AuditLog.id.desc()).limit(limit)
        if action:
            stmt = stmt.where(AuditLog.action == action)
        if user_id:
            stmt = stmt.where(AuditLog.user_id == user_id)
        return list(self.db.execute(stmt).scalars().all())


class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, db: Session):
        super().__init__(db, Notification)

    def for_user(self, user_id: int, limit: int = 50, unread_only: bool = False) -> List[Notification]:
        stmt = select(Notification).where(Notification.user_id == user_id).order_by(Notification.id.desc()).limit(limit)
        if unread_only:
            stmt = stmt.where(Notification.is_read.is_(False))
        return list(self.db.execute(stmt).scalars().all())

    def unread_count(self, user_id: int) -> int:
        return self.db.scalar(
            select(func.count()).select_from(Notification).where(
                Notification.user_id == user_id, Notification.is_read.is_(False)
            )
        ) or 0

    def mark_read(self, user_id: int, ids: Optional[List[int]] = None, all_flag: bool = False) -> int:
        from sqlalchemy import update
        stmt = update(Notification).where(Notification.user_id == user_id).values(is_read=True)
        if not all_flag and ids:
            stmt = stmt.where(Notification.id.in_(ids))
        result = self.db.execute(stmt)
        self.db.commit()
        return result.rowcount or 0


class SettingRepository(BaseRepository[Setting]):
    def __init__(self, db: Session):
        super().__init__(db, Setting)

    def get_by_key(self, key: str) -> Optional[Setting]:
        return self.db.scalar(select(Setting).where(Setting.key == key))

    def get_value(self, key: str, default: str = "") -> str:
        s = self.get_by_key(key)
        return s.value if s else default

    def all_grouped(self) -> dict:
        rows = self.db.execute(select(Setting).order_by(Setting.category, Setting.key)).scalars().all()
        grouped: dict = {}
        for r in rows:
            grouped.setdefault(r.category, []).append(r.to_dict())
        return grouped

    def set_value(self, key: str, value: str, category: str = "general",
                  is_secret: bool = False, description: str = "", updated_by: Optional[int] = None) -> Setting:
        s = self.get_by_key(key)
        if s is None:
            s = Setting(key=key, value=value, category=category, is_secret=is_secret,
                        description=description, updated_by=updated_by)
            self.db.add(s)
        else:
            s.value = value
            if is_secret:
                s.is_secret = True
            s.updated_by = updated_by
        self.db.commit()
        return s


class TaskJobRepository(BaseRepository[TaskJob]):
    def __init__(self, db: Session):
        super().__init__(db, TaskJob)

    def recent(self, limit: int = 50) -> List[TaskJob]:
        return list(self.db.execute(select(TaskJob).order_by(TaskJob.id.desc()).limit(limit)).scalars().all())

    def update_progress(self, job_id: int, progress: float, message: str = "") -> None:
        job = self.get(job_id)
        if job:
            job.progress = progress
            if message:
                job.message = message
            self.db.commit()


class ReportRepository(BaseRepository[Report]):
    def __init__(self, db: Session):
        super().__init__(db, Report)

    def recent(self, limit: int = 50) -> List[Report]:
        return list(self.db.execute(select(Report).order_by(Report.id.desc()).limit(limit)).scalars().all())


class TimelineRepository(BaseRepository[KnowledgeTimelineEvent]):
    def __init__(self, db: Session):
        super().__init__(db, KnowledgeTimelineEvent)

    def recent(self, limit: int = 100, entity_name: str = "") -> List[KnowledgeTimelineEvent]:
        stmt = select(KnowledgeTimelineEvent).order_by(KnowledgeTimelineEvent.occurred_at.desc()).limit(limit)
        if entity_name:
            stmt = stmt.where(KnowledgeTimelineEvent.entity_name == entity_name)
        return list(self.db.execute(stmt).scalars().all())


class RecommendationRepository(BaseRepository[Recommendation]):
    def __init__(self, db: Session):
        super().__init__(db, Recommendation)

    def for_user(self, user_id: int, limit: int = 20) -> List[Recommendation]:
        return list(
            self.db.execute(
                select(Recommendation).where(
                    Recommendation.user_id == user_id, Recommendation.is_dismissed.is_(False)
                ).order_by(Recommendation.score.desc()).limit(limit)
            ).scalars().all()
        )


class SearchHistoryRepository(BaseRepository[SearchHistory]):
    def __init__(self, db: Session):
        super().__init__(db, SearchHistory)

    def for_user(self, user_id: int, limit: int = 30) -> List[SearchHistory]:
        return list(
            self.db.execute(
                select(SearchHistory).where(SearchHistory.user_id == user_id).order_by(SearchHistory.id.desc()).limit(limit)
            ).scalars().all()
        )

    def recent_global(self, limit: int = 30) -> List[SearchHistory]:
        return list(self.db.execute(select(SearchHistory).order_by(SearchHistory.id.desc()).limit(limit)).scalars().all())


class CollaborationRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_spaces(self) -> List[CollaborationSpace]:
        return list(self.db.execute(select(CollaborationSpace).order_by(CollaborationSpace.id.desc())).scalars().all())

    def get_space(self, space_id: int) -> Optional[CollaborationSpace]:
        return self.db.get(CollaborationSpace, space_id)

    def create_space(self, name: str, description: str, space_type: str, created_by: Optional[int]) -> CollaborationSpace:
        s = CollaborationSpace(name=name, description=description, space_type=space_type, created_by=created_by)
        self.db.add(s)
        self.db.commit()
        return s

    def post_message(self, space_id: int, user_id: int, content: str) -> Message:
        m = Message(space_id=space_id, user_id=user_id, content=content)
        self.db.add(m)
        self.db.commit()
        return m
