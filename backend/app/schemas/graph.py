"""Knowledge Graph schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class EntityOut(BaseModel):
    id: int
    name: str
    type: str
    description: str = ""
    aliases: List[str] = []
    source_count: int = 0
    confidence: float = 0.5
    is_core: bool = False
    degree: int = 0
    properties: Dict[str, Any] = {}


class RelationshipOut(BaseModel):
    id: int
    source_id: int
    target_id: int
    type: str
    label: str = ""
    weight: float = 1.0
    confidence: float = 0.5
    evidence: str = ""
    source_name: str = ""
    target_name: str = ""


class EntityCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    type: str = Field(default="topic", pattern="^(person|org|department|project|policy|location|product|event|technology|topic)$")
    description: str = ""
    aliases: List[str] = []
    properties: Dict[str, Any] = {}


class EntityUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    description: Optional[str] = None
    aliases: Optional[List[str]] = None
    properties: Optional[Dict[str, Any]] = None
    is_core: Optional[bool] = None


class RelationshipCreate(BaseModel):
    source_id: int
    target_id: int
    type: str = Field(default="related_to", min_length=1, max_length=64)
    label: str = ""
    weight: float = 1.0
    evidence: str = ""


class CommunityOut(BaseModel):
    id: int
    name: str
    size: int
    entities: List[Dict[str, Any]] = []
    top_entity: str = ""
    density: float = 0.0
