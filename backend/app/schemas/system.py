"""System schemas: notifications, settings, audit, jobs."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str = ""
    category: str = "system"
    link: str = ""
    is_read: bool = False
    created_at: Optional[str] = None


class NotificationMarkRequest(BaseModel):
    ids: Optional[List[int]] = None
    all: bool = False


class SettingUpdate(BaseModel):
    value: str
    is_secret: Optional[bool] = None


class SettingsBulkUpdate(BaseModel):
    settings: List[Dict[str, Any]]


class AuditFilter(BaseModel):
    action: Optional[str] = None
    user_id: Optional[int] = None
    days: int = Field(30, ge=1, le=365)
    limit: int = Field(100, ge=1, le=500)


class JobOut(BaseModel):
    id: int
    task_name: str
    status: str
    progress: float
    message: str = ""
    error: str = ""
    result: Dict[str, Any] = {}
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class FeedbackCreate(BaseModel):
    query: str
    document_id: Optional[int] = None
    rating: int = Field(3, ge=1, le=5)
    comment: str = ""
