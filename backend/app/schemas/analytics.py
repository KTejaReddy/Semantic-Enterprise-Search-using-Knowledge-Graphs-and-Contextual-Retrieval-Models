"""Analytics & reporting schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class TimeRange(BaseModel):
    days: int = 30
    start: Optional[str] = None
    end: Optional[str] = None


class AnalyticsResponse(BaseModel):
    summary: Dict[str, Any]
    charts: Dict[str, Any]
    top_documents: List[Dict[str, Any]] = []
    top_entities: List[Dict[str, Any]] = []
    activity: List[Dict[str, Any]] = []


class ReportCreate(BaseModel):
    title: str
    report_type: str = "custom"
    description: str = ""
    config: Dict[str, Any] = {}
