"""AI provider, prompt, inference repositories."""

import json
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.ai import (
    AIProvider, EmbeddingModel, InferenceLog, PromptRun, PromptTemplate
)
from app.repositories.base import BaseRepository


class AIProviderRepository(BaseRepository[AIProvider]):
    def __init__(self, db: Session):
        super().__init__(db, AIProvider)

    def list_active(self) -> List[AIProvider]:
        return list(self.db.execute(select(AIProvider).where(AIProvider.is_active.is_(True))).scalars().all())

    def get_default(self) -> Optional[AIProvider]:
        return self.db.scalar(
            select(AIProvider).where(AIProvider.is_default.is_(True), AIProvider.is_active.is_(True))
        ) or self.db.scalar(select(AIProvider).where(AIProvider.is_active.is_(True)).order_by(AIProvider.id))

    def clear_default(self) -> None:
        for p in self.list_active():
            p.is_default = False
        self.db.commit()


class PromptRepository(BaseRepository[PromptTemplate]):
    def __init__(self, db: Session):
        super().__init__(db, PromptTemplate)

    def list_public(self, user_id: Optional[int] = None, purpose: str = "") -> List[PromptTemplate]:
        stmt = select(PromptTemplate).where(PromptTemplate.is_public.is_(True))
        if user_id:
            stmt = select(PromptTemplate).where(
                (PromptTemplate.is_public.is_(True)) | (PromptTemplate.created_by == user_id)
            )
        if purpose:
            stmt = stmt.where(PromptTemplate.purpose == purpose)
        return list(self.db.execute(stmt.order_by(PromptTemplate.id.desc())).scalars().all())


class PromptRunRepository(BaseRepository[PromptRun]):
    def __init__(self, db: Session):
        super().__init__(db, PromptRun)

    def recent(self, limit: int = 50) -> List[PromptRun]:
        return list(self.db.execute(select(PromptRun).order_by(PromptRun.id.desc()).limit(limit)).scalars().all())


class InferenceLogRepository(BaseRepository[InferenceLog]):
    def __init__(self, db: Session):
        super().__init__(db, InferenceLog)

    def recent(self, limit: int = 100, provider_id: Optional[int] = None,
               status: str = "", kind: str = "") -> List[InferenceLog]:
        stmt = select(InferenceLog).order_by(InferenceLog.id.desc()).limit(limit)
        if provider_id:
            stmt = stmt.where(InferenceLog.provider_id == provider_id)
        if status:
            stmt = stmt.where(InferenceLog.status == status)
        if kind:
            stmt = stmt.where(InferenceLog.kind == kind)
        return list(self.db.execute(stmt).scalars().all())

    def count_by_status(self) -> dict:
        rows = self.db.execute(
            select(InferenceLog.status, func.count()).group_by(InferenceLog.status)
        ).all()
        return {r[0]: r[1] for r in rows}

    def total_tokens(self) -> int:
        return self.db.scalar(select(func.coalesce(func.sum(InferenceLog.total_tokens), 0))) or 0


class EmbeddingModelRepository(BaseRepository[EmbeddingModel]):
    def __init__(self, db: Session):
        super().__init__(db, EmbeddingModel)

    def get_active(self) -> Optional[EmbeddingModel]:
        return self.db.scalar(select(EmbeddingModel).where(EmbeddingModel.is_active.is_(True)).order_by(EmbeddingModel.id))

    def get_by_key(self, key: str) -> Optional[EmbeddingModel]:
        return self.db.scalar(select(EmbeddingModel).where(EmbeddingModel.model_key == key))
