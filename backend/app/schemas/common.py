"""Shared schema primitives."""

from typing import Any, Dict, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Message(BaseModel):
    message: str


class Paginated(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    pages: int


class PageParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=200)
    search: Optional[str] = None
    sort_by: Optional[str] = None
    sort_desc: bool = False


class KeyValue(BaseModel):
    key: str
    value: Any


class IdResponse(BaseModel):
    id: int


class BulkIds(BaseModel):
    ids: List[int]
