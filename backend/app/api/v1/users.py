"""User & role management routes (admin-only for mutation)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import RoleCreate, RoleUpdate, UserCreate, UserUpdate
from app.services.user_admin_service import user_admin_service

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
def list_users(
    q: str = "",
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("users.read")),
):
    return user_admin_service.list_users(db, q, limit)


@router.post("")
def create_user(body: UserCreate, db: Session = Depends(get_db),
                _: User = Depends(require_permission("users.write"))):
    return user_admin_service.create_user(db, body)


@router.patch("/{user_id}")
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db),
                _: User = Depends(require_permission("users.write"))):
    return user_admin_service.update_user(db, user_id, body)


@router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db),
                _: User = Depends(require_permission("users.delete"))):
    return user_admin_service.delete_user(db, user_id)


@router.get("/roles")
def list_roles(db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    return user_admin_service.list_roles(db)


@router.get("/permissions")
def list_permissions(db: Session = Depends(get_db),
                     _: User = Depends(require_permission("users.read"))):
    return user_admin_service.list_permissions(db)


@router.post("/roles")
def create_role(body: RoleCreate, db: Session = Depends(get_db),
                _: User = Depends(require_permission("users.write"))):
    return user_admin_service.create_role(db, body)


@router.patch("/roles/{role_id}")
def update_role(role_id: int, body: RoleUpdate, db: Session = Depends(get_db),
                _: User = Depends(require_permission("users.write"))):
    return user_admin_service.update_role(db, role_id, body)
