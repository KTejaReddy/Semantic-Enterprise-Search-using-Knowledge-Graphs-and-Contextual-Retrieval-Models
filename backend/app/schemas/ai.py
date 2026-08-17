"""AI provider, prompt studio & model manager schemas."""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# --- Providers ---
class ProviderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    provider_type: str = Field(pattern="^(openai|claude|gemini|groq|deepseek|openrouter|mistral|ollama|azure|compatible)$")
    base_url: str = ""
    api_key: str = ""
    is_default: bool = False
    is_active: bool = True
    supports_chat: bool = True
    supports_embeddings: bool = False
    supports_vision: bool = False
    config: Dict[str, Any] = {}


class ProviderUpdate(BaseModel):
    name: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    is_default: Optional[bool] = None
    is_active: Optional[bool] = None
    supports_chat: Optional[bool] = None
    supports_embeddings: Optional[bool] = None
    supports_vision: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None


class ProviderTestRequest(BaseModel):
    provider_id: Optional[int] = None
    model: Optional[str] = None


class ProviderTestResponse(BaseModel):
    ok: bool
    latency_ms: int
    model: str
    message: str


class ProviderOut(BaseModel):
    id: int
    name: str
    provider_type: str
    base_url: str = ""
    api_key_masked: str = ""
    is_default: bool = False
    is_active: bool = True
    supports_chat: bool = True
    supports_embeddings: bool = False
    supports_vision: bool = False
    config: Dict[str, Any] = {}
    last_status: str = "unknown"
    last_error: str = ""
    last_checked_at: Optional[str] = None


# --- Prompts ---
class PromptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    description: str = ""
    purpose: str = Field(default="qa", pattern="^(qa|summary|extract|rewrite|classify|generate)$")
    template: str = Field(min_length=1)
    variables: List[str] = []
    system_prompt: str = ""
    temperature: float = Field(0.3, ge=0.0, le=2.0)
    max_tokens: int = Field(1024, ge=16, le=32768)
    provider_id: Optional[int] = None
    is_public: bool = True


class PromptUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    purpose: Optional[str] = None
    template: Optional[str] = None
    variables: Optional[List[str]] = None
    system_prompt: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    provider_id: Optional[int] = None
    is_public: Optional[bool] = None


class PromptRunRequest(BaseModel):
    prompt_id: int
    variables: Dict[str, Any] = {}
    provider_id: Optional[int] = None
    model: Optional[str] = None


class PromptRunResponse(BaseModel):
    output: str
    prompt_id: int
    provider_name: str
    model: str
    tokens_used: int
    latency_ms: int


# --- Embedding models ---
class EmbeddingModelCreate(BaseModel):
    name: str
    model_key: str
    kind: str = Field(default="local", pattern="^(local|provider)$")
    dimension: int = 384
    is_active: bool = True


class EmbeddingModelUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None


# --- Inference ---
class InferenceLogFilter(BaseModel):
    provider_id: Optional[int] = None
    status: Optional[str] = None
    kind: Optional[str] = None
    limit: int = Field(100, ge=1, le=500)
