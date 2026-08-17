"""Identity & access models: roles, users, permissions (RBAC)."""

from datetime import datetime
from typing import List

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.core.security import hash_password


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    resource: Mapped[str] = mapped_column(String(64), default="")  # e.g. document, graph, provider
    action: Mapped[str] = mapped_column(String(64), default="")    # e.g. read, write, delete, admin

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "resource": self.resource,
            "action": self.action,
        }


role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", ForeignKey("roles.id"), primary_key=True),
    Column("permission_id", ForeignKey("permissions.id"), primary_key=True),
)


class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64))
    description: Mapped[str] = mapped_column(Text, default="")
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)

    permissions: Mapped[List[Permission]] = relationship(
        secondary=role_permissions, lazy="selectin"
    )
    users: Mapped[List["User"]] = relationship(back_populates="role")

    def to_dict(self, include_permissions: bool = True) -> dict:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "is_system": self.is_system,
            "permissions": [p.code for p in self.permissions] if include_permissions else [],
        }


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    password_hash: Mapped[str] = mapped_column(String(255))
    department: Mapped[str] = mapped_column(String(128), default="")
    title: Mapped[str] = mapped_column(String(128), default="")
    avatar_color: Mapped[str] = mapped_column(String(16), default="#6366f1")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    role: Mapped[Role] = relationship(back_populates="users", lazy="selectin")

    def to_dict(self, include_role: bool = True) -> dict:
        return {
            "id": self.id,
            "email": self.email,
            "full_name": self.full_name,
            "department": self.department,
            "title": self.title,
            "avatar_color": self.avatar_color,
            "is_active": self.is_active,
            "is_verified": self.is_verified,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login_at": self.last_login_at.isoformat() if self.last_login_at else None,
            "role": self.role.to_dict() if include_role and self.role else None,
            "role_code": self.role.code if self.role else None,
        }

    def check_password(self, plain: str) -> bool:
        from app.core.security import verify_password
        return verify_password(plain, self.password_hash)

    def set_password(self, plain: str) -> None:
        self.password_hash = hash_password(plain)

    @property
    def permissions(self) -> set[str]:
        return {p.code for p in (self.role.permissions if self.role else [])}

    def has_permission(self, code: str) -> bool:
        if self.role and self.role.code == "admin":
            return True
        return code in self.permissions
