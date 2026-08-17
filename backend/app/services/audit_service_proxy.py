"""Audit helper proxy (avoids circular imports between services)."""

from typing import Any, Dict, Optional


def audit(db, user_id, user_email, action, resource_type="", resource_id="",
          details=None, ip="", user_agent="", status="success"):
    from app.models.system import AuditLog
    import json
    try:
        db.add(AuditLog(
            user_id=user_id,
            user_email=user_email or "",
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else "",
            details=json.dumps(details or {}),
            ip_address=ip,
            user_agent=user_agent[:255],
            status=status,
        ))
        db.commit()
    except Exception:
        pass
