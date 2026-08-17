"""AI Assistant schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AssistantMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant|system)$")
    content: str


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    conversation: List[AssistantMessage] = []
    use_rag: bool = True
    top_k: int = Field(5, ge=1, le=20)
    provider_id: Optional[int] = None
    model: Optional[str] = None
    mode: str = Field(default="hybrid", pattern="^(hybrid|semantic|keyword|graph)$")
    stream: bool = False


class Citation(BaseModel):
    document_id: int
    title: str
    snippet: str
    score: float


class EntityLink(BaseModel):
    entity_id: int
    name: str
    entity_type: str


class GraphPathRef(BaseModel):
    path: List[Dict[str, Any]]


class AnswerResponse(BaseModel):
    answer: str
    mode: str
    citations: List[Citation] = []
    related_entities: List[EntityLink] = []
    graph_paths: List[GraphPathRef] = []
    confidence: float
    latency_ms: int
    provider: str
    model: str
    tokens_used: int = 0
    reasoning: Optional[str] = None


class SummaryRequest(BaseModel):
    document_id: int
    style: str = Field(default="concise", pattern="^(concise|detailed|bullet|executive)$")
    provider_id: Optional[int] = None


class SummaryResponse(BaseModel):
    document_id: int
    title: str
    summary: str
    style: str
    provider: str
    model: str


class ExtractionRequest(BaseModel):
    document_id: int
    method: str = Field(default="rules", pattern="^(rules|spacy|llm)$")


class ExtractionResponse(BaseModel):
    document_id: int
    entities: List[Dict[str, Any]]
    relationships: List[Dict[str, Any]]
    method: str
    entity_count: int
    relationship_count: int
