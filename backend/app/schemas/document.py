"""Document management schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class DocumentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=512)
    description: str = ""
    category: str = "general"
    content: str = ""
    doc_type: str = "text"
    author: str = ""
    source: str = "manual"
    metadata: Dict[str, Any] = {}
    is_public: bool = False


class DocumentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    content: Optional[str] = None
    author: Optional[str] = None
    is_public: Optional[bool] = None


class ChunkOut(BaseModel):
    id: int
    document_id: int
    chunk_index: int
    content: str
    token_count: int
    metadata: Dict[str, Any] = {}


class VersionOut(BaseModel):
    id: int
    document_id: int
    version_number: int
    title: str
    change_summary: str
    created_at: Optional[str] = None


class DocumentOut(BaseModel):
    id: int
    title: str
    description: str = ""
    doc_type: str = "text"
    category: str = "general"
    status: str = "uploaded"
    file_name: str = ""
    file_size: int = 0
    language: str = "en"
    author: str = ""
    source: str = "upload"
    is_public: bool = False
    version: int = 1
    processing_error: str = ""
    created_by: Optional[int] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    chunk_count: int = 0
    entity_count: int = 0
    topics: List[str] = []
    summary: str = ""
    content: Optional[str] = None


class VersionCreate(BaseModel):
    title: Optional[str] = None
    content: str
    change_summary: str = ""


class LinkCreate(BaseModel):
    target_id: int
    relation: str = "related"
    strength: float = 0.5
    reason: str = ""


class TopicOut(BaseModel):
    id: int
    name: str
    description: str = ""
    keywords: List[str] = []
