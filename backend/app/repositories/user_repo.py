"""User & role repository."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import Permission, Role, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: Session):
        super().__init__(db, User)

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.scalar(select(User).where(User.email == email.lower()))

    def list_active(self, limit: int = 200) -> List[User]:
        return list(
            self.db.execute(
                select(User).where(User.is_active.is_(True)).order_by(User.created_at.desc()).limit(limit)
            ).scalars().all()
        )

    def search(self, q: str = "", limit: int = 100) -> List[User]:
        stmt = select(User).order_by(User.created_at.desc()).limit(limit)
        if q:
            like = f"%{q}%"
            stmt = (
                select(User)
                .where(User.email.ilike(like) | User.full_name.ilike(like))
                .order_by(User.created_at.desc())
                .limit(limit)
            )
        return list(self.db.execute(stmt).scalars().all())


class RoleRepository(BaseRepository[Role]):
    def __init__(self, db: Session):
        super().__init__(db, Role)

    def get_by_code(self, code: str) -> Optional[Role]:
        return self.db.scalar(select(Role).where(Role.code == code))

    def list_all(self) -> List[Role]:
        return list(self.db.execute(select(Role).order_by(Role.id)).scalars().all())


class PermissionRepository(BaseRepository[Permission]):
    def __init__(self, db: Session):
        super().__init__(db, Permission)

    def get_by_code(self, code: str) -> Optional[Permission]:
        return self.db.scalar(select(Permission).where(Permission.code == code))

    def list_all(self) -> List[Permission]:
        return list(self.db.execute(select(Permission).order_by(Permission.resource, Permission.action)).scalars().all())
