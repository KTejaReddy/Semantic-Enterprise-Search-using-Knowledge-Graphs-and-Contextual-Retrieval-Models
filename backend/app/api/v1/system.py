"""System routes — notifications, settings, recommendations, timeline, collaboration."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.security import encrypt_secret
from app.db.session import get_db
from app.models.user import User
from app.repositories.system_repo import (
    CollaborationRepository, NotificationRepository, RecommendationRepository,
    SettingRepository, TimelineRepository
)
from app.schemas.system import NotificationMarkRequest, SettingUpdate
from app.services.audit_service_proxy import audit
from app.services.recommendation_service import recommendation_service

router = APIRouter(prefix="/system", tags=["system"])


# --- Notifications -----------------------------------------------------------
@router.get("/notifications")
def list_notifications(limit: int = Query(50, ge=1, le=200),
                       unread_only: bool = False,
                       db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [n.to_dict() for n in NotificationRepository(db).for_user(user.id, limit, unread_only)]


@router.get("/notifications/unread-count")
def unread_count(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return {"count": NotificationRepository(db).unread_count(user.id)}


@router.post("/notifications/mark-read")
def mark_read(body: NotificationMarkRequest, db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    count = NotificationRepository(db).mark_read(user.id, body.ids, body.all)
    return {"updated": count}


# --- Recommendations -----------------------------------------------------------
@router.get("/recommendations")
def recommendations(limit: int = Query(10, ge=1, le=30),
                    db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return recommendation_service.for_user(db, user.id, limit)


@router.post("/recommendations/{rec_id}/dismiss")
def dismiss_recommendation(rec_id: int, db: Session = Depends(get_db),
                           user: User = Depends(get_current_user)):
    recommendation_service.dismiss(db, rec_id, user.id)
    return {"message": "Dismissed"}


# --- Knowledge timeline --------------------------------------------------------
@router.get("/timeline")
def timeline(entity_name: str = "", limit: int = Query(100, ge=1, le=500),
             db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [e.to_dict() for e in TimelineRepository(db).recent(limit, entity_name)]


# --- Settings -------------------------------------------------------------------
@router.get("/settings")
def get_settings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return SettingRepository(db).all_grouped()


@router.put("/settings")
def update_settings(body: dict, db: Session = Depends(get_db),
                    user: User = Depends(require_permission("settings.write"))):
    """Bulk update settings: {"key": {"value": "...", "is_secret": bool}}"""
    repo = SettingRepository(db)
    updated = []
    for key, val in body.items():
        if not isinstance(val, dict):
            continue
        value = str(val.get("value", ""))
        if val.get("is_secret") and value and not value.startswith("ses-enc:"):
            value = "ses-enc:" + encrypt_secret(value)
        s = repo.set_value(key, value, updated_by=user.id)
        updated.append(s.to_dict())
    audit(db, user.id, user.email, "settings.update", "settings", "", {"keys": list(body.keys())})
    return {"updated": updated}


@router.post("/settings/sync")
def sync_defaults(db: Session = Depends(get_db),
                  user: User = Depends(require_permission("settings.write"))):
    from app.seed import ensure_default_settings
    ensure_default_settings(db)
    return {"message": "Defaults synced"}


# --- Collaboration ---------------------------------------------------------------
@router.get("/collaboration/spaces")
def list_spaces(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [s.to_dict() for s in CollaborationRepository(db).list_spaces()]


@router.post("/collaboration/spaces")
def create_space(body: dict, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    s = CollaborationRepository(db).create_space(
        body.get("name", "New Space"), body.get("description", ""),
        body.get("space_type", "team"), user.id,
    )
    return s.to_dict()


@router.get("/collaboration/spaces/{space_id}")
def get_space(space_id: int, db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    s = CollaborationRepository(db).get_space(space_id)
    if s is None:
        from app.core.exceptions import NotFoundError
        raise NotFoundError("Space not found")
    return s.to_dict(include_messages=True)


@router.post("/collaboration/spaces/{space_id}/messages")
def post_message(space_id: int, body: dict, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    m = CollaborationRepository(db).post_message(space_id, user.id, body.get("content", ""))
    return m.to_dict()
