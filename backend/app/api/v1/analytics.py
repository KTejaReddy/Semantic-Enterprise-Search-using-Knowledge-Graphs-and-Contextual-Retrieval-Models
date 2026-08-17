"""Analytics & reporting routes."""

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.db.session import get_db
from app.models.system import Report
from app.models.user import User
from app.repositories.system_repo import ReportRepository
from app.schemas.analytics import AnalyticsResponse, ReportCreate
from app.services.analytics_service import analytics_service
from app.services.audit_service_proxy import audit

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/dashboard", response_model=AnalyticsResponse)
def dashboard(days: int = Query(30, ge=1, le=365),
              db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return analytics_service.dashboard(db, days)


@router.get("/reports")
def list_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [r.to_dict() for r in ReportRepository(db).recent(100)]


@router.post("/reports")
def create_report(body: ReportCreate, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("reports.write"))):
    data = analytics_service.reports_data(db, body.report_type, body.config)
    r = Report(
        title=body.title, report_type=body.report_type, description=body.description,
        config_json=body.config and str(body.config), data_json=str(data),
        created_by=user.id,
    )
    # store compact json
    import json
    r.config_json = json.dumps(body.config or {})
    r.data_json = json.dumps(data, default=str)
    db.add(r)
    db.commit()
    audit(db, user.id, user.email, "report.create", "report", r.id, {"title": body.title})
    return r.to_dict()


@router.get("/reports/{report_id}")
def get_report(report_id: int, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    r = ReportRepository(db).get_or_404(report_id)
    return r.to_dict()


@router.delete("/reports/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("reports.write"))):
    ReportRepository(db).delete(report_id)
    return {"message": "Report deleted"}
