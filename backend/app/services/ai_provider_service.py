"""AI Provider service.

Bring-Your-Own-Key architecture: users register providers (OpenAI, Claude,
Gemini, Groq, DeepSeek, OpenRouter, Mistral, Ollama, Azure OpenAI, generic
OpenAI-compatible) with their own API keys. Keys are encrypted at rest and
never returned by the API. Every supported chat API is reached through an
OpenAI-compatible HTTP interface, except Anthropic which uses its own.

Ollama needs no key. Azure uses a deployment-scoped base URL.
"""

import json
import logging
import time
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings
from app.core.exceptions import ProviderError
from app.core.security import decrypt_secret, encrypt_secret, mask_secret
from app.models.ai import AIProvider, InferenceLog
from app.repositories.ai_repo import AIProviderRepository, InferenceLogRepository
from app.db.session import session_scope

logger = logging.getLogger(__name__)

PROVIDER_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        "embedding_models": ["text-embedding-3-small", "text-embedding-3-large", "text-embedding-ada-002"],
        "supports_chat": True, "supports_embeddings": True, "supports_vision": True,
    },
    "claude": {
        "base_url": "https://api.anthropic.com/v1",
        "models": ["claude-3-5-sonnet-latest", "claude-3-5-haiku-latest", "claude-3-opus-latest"],
        "supports_chat": True, "supports_embeddings": False, "supports_vision": True,
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "models": ["gemini-2.0-flash", "gemini-1.5-pro", "gemini-1.5-flash"],
        "supports_chat": True, "supports_embeddings": True, "supports_vision": True,
    },
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "models": ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"],
        "supports_chat": True, "supports_embeddings": False, "supports_vision": False,
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "supports_chat": True, "supports_embeddings": False, "supports_vision": False,
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "models": ["anthropic/claude-3.5-sonnet", "openai/gpt-4o", "meta-llama/llama-3.3-70b-instruct"],
        "supports_chat": True, "supports_embeddings": False, "supports_vision": True,
    },
    "mistral": {
        "base_url": "https://api.mistral.ai/v1",
        "models": ["mistral-large-latest", "mistral-small-latest", "open-mistral-nemo"],
        "supports_chat": True, "supports_embeddings": True, "supports_vision": False,
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "models": ["llama3.1", "qwen2.5", "mistral", "nomic-embed-text"],
        "supports_chat": True, "supports_embeddings": True, "supports_vision": False,
        "no_key": True,
    },
    "azure": {
        "base_url": "https://YOUR-RESOURCE.openai.azure.com/openai/v1",
        "models": ["gpt-4o", "gpt-4o-mini"],
        "supports_chat": True, "supports_embeddings": True, "supports_vision": True,
        "api_version": "2024-06-01",
    },
    "compatible": {
        "base_url": "http://localhost:8001/v1",
        "models": ["default"],
        "supports_chat": True, "supports_embeddings": True, "supports_vision": False,
    },
}


class AIProviderService:
    def __init__(self, db: Optional[Any] = None) -> None:
        self.db = db

    # ------------------------------------------------------------------
    def _repo(self) -> AIProviderRepository:
        if self.db is not None:
            return AIProviderRepository(self.db)
        # Fall back to a fresh session (used from event handlers)
        from app.db.session import SessionLocal
        session = SessionLocal()
        self._auto_session = session
        return AIProviderRepository(session)

    # ------------------------------------------------------------------
    def get_default_provider(self) -> Optional[AIProvider]:
        from app.db.session import SessionLocal
        db = SessionLocal()
        try:
            return AIProviderRepository(db).get_default()
        finally:
            db.close()

    def get_provider(self, provider_id: Optional[int]) -> Optional[AIProvider]:
        from app.db.session import SessionLocal
        db = SessionLocal()
        try:
            repo = AIProviderRepository(db)
            if provider_id:
                return repo.get(provider_id)
            return repo.get_default()
        finally:
            db.close()

    # ------------------------------------------------------------------
    def _client_headers(self, provider: AIProvider) -> Dict[str, str]:
        key = decrypt_secret(provider.api_key_encrypted) if provider.api_key_encrypted else ""
        if provider.provider_type == "ollama":
            return {"Content-Type": "application/json"}
        if provider.provider_type == "claude":
            headers = {
                "Content-Type": "application/json",
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
            }
            return headers
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = f"Bearer {key}"
        return headers

    def _base_url(self, provider: AIProvider) -> str:
        if provider.base_url:
            return provider.base_url.rstrip("/")
        return PROVIDER_DEFAULTS.get(provider.provider_type, {}).get("base_url", "").rstrip("/")

    # ------------------------------------------------------------------
    def chat(self, provider_id: int, messages: List[Dict[str, str]],
             model: Optional[str] = None, temperature: float = 0.3,
             max_tokens: int = 1024, user_id: Optional[int] = None,
             kind: str = "chat") -> str:
        """Send a chat completion and return the text response."""
        from app.db.session import SessionLocal
        db = SessionLocal()
        try:
            provider = AIProviderRepository(db).get(provider_id)
            if provider is None:
                raise ProviderError("AI provider not found")
            if not provider.is_active:
                raise ProviderError(f"Provider '{provider.name}' is inactive")
            if not provider.supports_chat:
                raise ProviderError(f"Provider '{provider.name}' does not support chat")

            start = time.monotonic()
            try:
                output = self._call_chat(provider, messages, model, temperature, max_tokens)
                status, err, tokens = "success", "", output.get("usage", 0)
            except Exception as exc:
                output_text = ""
                status, err = "error", str(exc)
                tokens = 0
                self._record_failure(provider, err)
                raise ProviderError(f"Provider '{provider.name}' error: {exc}") from exc

            latency = int((time.monotonic() - start) * 1000)
            self._log_inference(db, provider, model or "", kind, tokens, latency, status, err, user_id)
            db.commit()
            return output.get("text", "")

        finally:
            db.close()

    def _call_chat(self, provider: AIProvider, messages: List[Dict[str, str]],
                   model: Optional[str], temperature: float, max_tokens: int) -> Dict[str, Any]:
        url = f"{self._base_url(provider)}/chat/completions"
        payload: Dict[str, Any] = {
            "model": model or self._default_model(provider),
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if provider.provider_type == "azure":
            url += f"?api-version={PROVIDER_DEFAULTS['azure'].get('api_version', '2024-06-01')}"

        if provider.provider_type == "claude":
            # Anthropic native format
            system = "\n".join(m["content"] for m in messages if m["role"] == "system")
            user_msgs = [m for m in messages if m["role"] != "system"]
            payload = {
                "model": model or self._default_model(provider),
                "messages": user_msgs,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            if system:
                payload["system"] = system

        with httpx.Client(timeout=settings.EMBEDDING_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=self._client_headers(provider), json=payload)
            if resp.status_code >= 400:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:400]}")
            data = resp.json()

        if provider.provider_type == "claude":
            text = data.get("content", [{}])[0].get("text", "") if isinstance(data.get("content"), list) else ""
            usage = data.get("usage", {}).get("input_tokens", 0) + data.get("usage", {}).get("output_tokens", 0)
        else:
            text = data.get("choices", [{}])[0].get("message", {}).get("content", "")
            usage = data.get("usage", {}).get("total_tokens", 0)
        return {"text": text, "usage": usage}

    def _default_model(self, provider: AIProvider) -> str:
        config = self._parse_config(provider)
        return config.get("model", "") or PROVIDER_DEFAULTS.get(provider.provider_type, {}).get("models", ["default"])[0]

    def _parse_config(self, provider: AIProvider) -> Dict[str, Any]:
        try:
            return json.loads(provider.config_json or "{}")
        except json.JSONDecodeError:
            return {}

    # ------------------------------------------------------------------
    def embed_texts(self, texts: List[str], provider_id: Optional[int] = None) -> List[List[float]]:
        from app.db.session import SessionLocal
        db = SessionLocal()
        try:
            provider = AIProviderRepository(db).get(provider_id) if provider_id else AIProviderRepository(db).get_default()
            if provider is None or not provider.supports_embeddings:
                return []
            url = f"{self._base_url(provider)}/embeddings"
            if provider.provider_type == "azure":
                url += f"?api-version={PROVIDER_DEFAULTS['azure'].get('api_version', '2024-06-01')}"
            model = self._parse_config(provider).get("embedding_model", "")
            if not model:
                candidates = PROVIDER_DEFAULTS.get(provider.provider_type, {}).get("embedding_models", [])
                model = candidates[0] if candidates else "default"
            payload = {"model": model, "input": texts}
            start = time.monotonic()
            with httpx.Client(timeout=settings.EMBEDDING_TIMEOUT_SECONDS) as client:
                resp = client.post(url, headers=self._client_headers(provider), json=payload)
                if resp.status_code >= 400:
                    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:400]}")
                data = resp.json()
            vectors = [item["embedding"] for item in data.get("data", [])]
            latency = int((time.monotonic() - start) * 1000)
            self._log_inference(db, provider, model, "embedding", 0, latency, "success", "", None)
            db.commit()
            return vectors
        except Exception as exc:
            logger.warning("Provider embedding failed: %s", exc)
            return []
        finally:
            db.close()

    # ------------------------------------------------------------------
    def test_connection(self, provider_id: int, model: Optional[str] = None) -> Dict[str, Any]:
        from app.db.session import SessionLocal
        db = SessionLocal()
        try:
            provider = AIProviderRepository(db).get(provider_id)
            if provider is None:
                raise ProviderError("Provider not found")
            start = time.monotonic()
            try:
                if provider.supports_chat:
                    out = self._call_chat(
                        provider,
                        [{"role": "user", "content": "Reply with the single word: ok"}],
                        model, 0.0, 16,
                    )
                    message = "Connected. Model responded: " + out.get("text", "")[:60]
                else:
                    self.embed_texts(["hello"], provider_id)
                    message = "Connected. Embedding model responded."
                provider.last_status = "ok"
                provider.last_error = ""
                provider.last_checked_at = time.time()
                status = "ok"
            except Exception as exc:
                provider.last_status = "error"
                provider.last_error = str(exc)[:500]
                provider.last_checked_at = time.time()
                status = "error"
                message = str(exc)[:200]
            db.commit()
            latency = int((time.monotonic() - start) * 1000)
            return {
                "ok": status == "ok",
                "latency_ms": latency,
                "model": model or self._default_model(provider),
                "message": message,
            }
        finally:
            db.close()

    # ------------------------------------------------------------------
    def _record_failure(self, provider: AIProvider, error: str) -> None:
        from app.db.session import SessionLocal
        db = SessionLocal()
        try:
            p = AIProviderRepository(db).get(provider.id)
            if p:
                p.last_status = "error"
                p.last_error = str(error)[:500]
                p.last_checked_at = time.time()
                db.commit()
        finally:
            db.close()

    def _log_inference(self, db, provider, model: str, kind: str, tokens: int,
                       latency_ms: int, status: str, error: str, user_id: Optional[int]) -> None:
        try:
            db.add(InferenceLog(
                provider_id=provider.id,
                provider_name=provider.name,
                model=model,
                kind=kind,
                total_tokens=tokens,
                latency_ms=latency_ms,
                status=status,
                error=error[:1000],
                created_by=user_id,
            ))
        except Exception:
            logger.exception("Failed to log inference")


# Module-level singleton
ai_provider_service = AIProviderService()
