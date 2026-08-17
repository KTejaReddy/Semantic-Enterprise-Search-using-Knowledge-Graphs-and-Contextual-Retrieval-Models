"""Entity & relationship repositories."""

import json
from typing import List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.graph import Entity, Relationship
from app.repositories.base import BaseRepository


class EntityRepository(BaseRepository[Entity]):
    def __init__(self, db: Session):
        super().__init__(db, Entity)

    def get_by_name(self, name: str) -> Optional[Entity]:
        return self.db.scalar(select(Entity).where(Entity.normalized_name == name.lower().strip()))

    def search(self, q: str = "", etype: str = "", limit: int = 100) -> List[Entity]:
        stmt = select(Entity).order_by(Entity.source_count.desc()).limit(limit)
        if q:
            like = f"%{q}%"
            stmt = select(Entity).where(
                or_(Entity.name.ilike(like), Entity.normalized_name.ilike(like))
            ).order_by(Entity.source_count.desc()).limit(limit)
        if etype:
            stmt = stmt.where(Entity.type == etype)
        return list(self.db.execute(stmt).scalars().all())

    def types_with_counts(self) -> List[dict]:
        rows = self.db.execute(
            select(Entity.type, func.count(), func.max(Entity.source_count)).group_by(Entity.type).order_by(func.count().desc())
        ).all()
        return [{"type": r[0], "count": r[1], "max_source_count": r[2]} for r in rows]

    def count(self) -> int:
        return self.db.scalar(select(func.count()).select_from(Entity)) or 0

    def top(self, limit: int = 10) -> List[Entity]:
        return list(
            self.db.execute(
                select(Entity).order_by(Entity.source_count.desc(), Entity.confidence.desc()).limit(limit)
            ).scalars().all()
        )


class RelationshipRepository(BaseRepository[Relationship]):
    def __init__(self, db: Session):
        super().__init__(db, Relationship)

    def existing(self, source_id: int, target_id: int, rtype: str) -> Optional[Relationship]:
        return self.db.scalar(
            select(Relationship).where(
                Relationship.source_id == source_id,
                Relationship.target_id == target_id,
                Relationship.type == rtype,
            )
        )

    def for_entity(self, entity_id: int) -> List[Relationship]:
        return list(
            self.db.execute(
                select(Relationship).where(
                    or_(Relationship.source_id == entity_id, Relationship.target_id == entity_id)
                )
            ).scalars().all()
        )

    def count(self) -> int:
        return self.db.scalar(select(func.count()).select_from(Relationship)) or 0

    def type_counts(self) -> List[dict]:
        rows = self.db.execute(
            select(Relationship.type, func.count()).group_by(Relationship.type).order_by(func.count().desc())
        ).all()
        return [{"type": r[0], "count": r[1]} for r in rows]
