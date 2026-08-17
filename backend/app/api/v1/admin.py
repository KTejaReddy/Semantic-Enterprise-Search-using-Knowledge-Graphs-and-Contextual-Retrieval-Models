"""Admin routes — platform supervision."""

import platform
import sys
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.config import settings
from app.db.session import get_db
from app.models.user import User
from app.repositories.system_repo import AuditLogRepository, TaskJobRepository
from app.services.analytics_service import analytics_service

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats")
def admin_stats(days: int = Query(30, ge=1, le=365),
                db: Session = Depends(get_db),
                user: User = Depends(require_permission("admin.read"))):
    return analytics_service.dashboard(db, days)


@router.get("/audit-logs")
def audit_logs(
    action: str = "",
    user_id: Optional[int] = None,
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("admin.audit.read")),
):
    logs = AuditLogRepository(db).recent(limit, action, user_id, days)
    return [l.to_dict() for l in logs]


@router.get("/jobs")
def list_jobs(limit: int = Query(50, ge=1, le=200),
              db: Session = Depends(get_db),
              user: User = Depends(require_permission("admin.read"))):
    return [j.to_dict() for j in TaskJobRepository(db).recent(limit)]


@router.get("/jobs/{job_id}")
def job_status(job_id: int, db: Session = Depends(get_db),
               user: User = Depends(require_permission("admin.read"))):
    return TaskJobRepository(db).get_or_404(job_id).to_dict()


@router.get("/health/system")
def system_health(user: User = Depends(require_permission("admin.read"))):
    import os
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "vector_backend": settings.VECTOR_BACKEND,
        "vector_count": 0,
        "database": "sqlite" if settings.sqlite else "postgresql",
        "storage": settings.STORAGE_BACKEND,
        "time": datetime.utcnow().isoformat(),
        "cwd": os.getcwd(),
    }
