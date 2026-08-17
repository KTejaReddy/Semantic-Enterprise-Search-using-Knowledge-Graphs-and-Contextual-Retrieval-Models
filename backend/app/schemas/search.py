"""Semantic search & hybrid retrieval schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1024)
    mode: str = Field(default="hybrid", pattern="^(hybrid|semantic|keyword|graph)$")
    filters: Dict[str, Any] = {}
    limit: int = Field(10, ge=1, le=100)
    offset: int = Field(0, ge=0)
    categories: List[str] = []
    doc_types: List[str] = []
    min_confidence: float = Field(0.0, ge=0.0, le=1.0)
    expand_context: bool = True
    explain: bool = True


class SearchResultItem(BaseModel):
    document_id: int
    title: str
    snippet: str
    score: float
    confidence: float
    matched_by: List[str] = []
    score_breakdown: Dict[str, float] = {}
    doc_type: str = "text"
    category: str = "general"
    created_at: Optional[str] = None
    entities: List[str] = []
    related_documents: List[Dict[str, Any]] = []
    related_entities: List[Dict[str, Any]] = []


class SearchResponse(BaseModel):
    query: str
    mode: str
    results: List[SearchResultItem]
    total: int
    latency_ms: int
    explanation: Optional[str] = None
    suggested_entities: List[Dict[str, Any]] = []
    expanded_query: str = ""


class EntitySearchRequest(BaseModel):
    query: str
    limit: int = Field(10, ge=1, le=100)


class PathRequest(BaseModel):
    source_id: int
    target_id: int
    max_depth: int = Field(6, ge=1, le=10)


class PathResponse(BaseModel):
    found: bool
    path: List[Dict[str, Any]] = []
    length: int = 0
    distance: float = 0.0


class CentralityRequest(BaseModel):
    metric: str = Field(default="degree", pattern="^(degree|betweenness|closeness|pagerank|eigenvector)$")
    limit: int = Field(20, ge=1, le=100)


class ClusterRequest(BaseModel):
    method: str = Field(default="louvain", pattern="^(louvain|label_propagation|greedy)$")
    min_cluster_size: int = Field(2, ge=1, le=50)


class GraphQuery(BaseModel):
    filters: Dict[str, Any] = {}
    types: List[str] = []
    search: str = ""
    limit: int = Field(200, ge=1, le=2000)
    include_documents: bool = True


class GraphQueryResponse(BaseModel):
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    stats: Dict[str, Any]
