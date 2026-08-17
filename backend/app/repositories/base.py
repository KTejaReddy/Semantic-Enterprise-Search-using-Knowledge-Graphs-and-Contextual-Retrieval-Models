"""Generic repository with CRUD primitives.

Concrete repositories subclass this with their model. Business rules live
in services; repositories only persist & query.
"""

from typing import Any, Generic, List, Optional, Type, TypeVar

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.db.session import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    def __init__(self, db: Session, model: Type[ModelType]):
        self.db = db
        self.model = model

    def get(self, obj_id: int) -> Optional[ModelType]:
        return self.db.get(self.model, obj_id)

    def get_or_404(self, obj_id: int) -> ModelType:
        from app.core.exceptions import NotFoundError
        obj = self.db.get(self.model, obj_id)
        if obj is None:
            raise NotFoundError(f"{self.model.__name__} with id={obj_id} not found")
        return obj

    def list(self, limit: int = 100, offset: int = 0) -> List[ModelType]:
        return list(
            self.db.execute(
                select(self.model).order_by(self.model.id.desc()).limit(limit).offset(offset)
            ).scalars().all()
        )

    def count(self) -> int:
        return self.db.scalar(select(func.count()).select_from(self.model)) or 0

    def create(self, **kwargs: Any) -> ModelType:
        obj = self.model(**kwargs)
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self, obj_id: int, **kwargs: Any) -> Optional[ModelType]:
        obj = self.get(obj_id)
        if obj is None:
            return None
        for key, value in kwargs.items():
            if value is not None:
                setattr(obj, key, value)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def delete(self, obj_id: int) -> bool:
        obj = self.get(obj_id)
        if obj is None:
            return False
        self.db.delete(obj)
        self.db.commit()
        return True

    def flush(self) -> None:
        self.db.flush()
