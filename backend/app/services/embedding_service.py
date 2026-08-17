"""Embedding generation service.

Strategy (never fails):
  1. If EMBEDDING_MODEL is "provider" and a configured provider supports
     embeddings, call it (BYOK — user's own API key).
  2. If sentence-transformers is installed, lazily load BGE/E5 model.
  3. Fallback: deterministic hashing embedder (trigram feature hashing +
     TF weighting) so the whole platform works offline with zero deps.

All embedders normalize to settings.VECTOR_DIMENSION.
"""

import hashlib
import logging
import re
import threading
from typing import List, Optional

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)

_STOPWORDS = set(
    """a an and are as at be but by for from has have in is it its of on or that the
    to was were will with this these those which what who whom whose can could should
    would may might must not no nor so than too very just about into over under again
    further once here there when where why how all any both each few more most other
    some such only own same than s t don now""".split()
)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_TRIGRAM_HASH_BITS = 18  # 2^18 = 262144 buckets


class _LocalModelLoader:
    """Lazy-loads sentence-transformers once, guarded by a lock."""

    _model = None
    _lock = threading.Lock()
    _failed = False

    @classmethod
    def get(cls):
        if cls._model is not None or cls._failed:
            return cls._model
        with cls._lock:
            if cls._model is not None or cls._failed:
                return cls._model
            try:
                from sentence_transformers import SentenceTransformer
                cls._model = SentenceTransformer(settings.EMBEDDING_MODEL if settings.EMBEDDING_MODEL not in ("local", "provider") else "all-MiniLM-L6-v2")
                logger.info("Loaded sentence-transformers model: %s", settings.EMBEDDING_MODEL)
                return cls._model
            except Exception as exc:  # noqa: BLE001
                cls._failed = True
                logger.warning("sentence-transformers unavailable (%s); using hashing embedder", exc)
                return None


def _hash_embed(text: str, dimension: Optional[int] = None) -> np.ndarray:
    """Deterministic hashing embedder with trigram hashing + TF weighting."""
    dim = dimension or settings.VECTOR_DIMENSION
    vec = np.zeros(dim, dtype=np.float32)
    tokens = _TOKEN_RE.findall(text.lower())
    counts: dict = {}
    for tok in tokens:
        if tok in _STOPWORDS or len(tok) < 3:
            continue
        counts[tok] = counts.get(tok, 0) + 1
    if not counts:
        return vec
    max_count = max(counts.values())
    for tok, c in counts.items():
        tf = 0.5 + 0.5 * (c / max_count)
        for n in range(len(tok) - 2):
            gram = tok[n : n + 3]
            digest = int(hashlib.md5(gram.encode()).hexdigest(), 16)
            bucket = digest % (1 << _TRIGRAM_HASH_BITS)
            sign = 1.0 if (digest >> 20) % 2 == 0 else -1.0
            idx = bucket % dim
            vec[idx] += sign * tf
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm
    return vec


def _normalize(vec: np.ndarray, target_dim: int) -> np.ndarray:
    if vec.ndim > 1:
        vec = vec.reshape(-1)
    if len(vec) >= target_dim:
        out = vec[:target_dim].copy()
    else:
        out = np.zeros(target_dim, dtype=np.float32)
        out[: len(vec)] = vec
    norm = np.linalg.norm(out)
    if norm > 1e-12:
        out = out / norm
    return out.astype(np.float32)


class EmbeddingService:
    def __init__(self) -> None:
        self.dimension = settings.VECTOR_DIMENSION
        self.model_name = settings.EMBEDDING_MODEL

    def embed(self, texts: List[str]) -> List[np.ndarray]:
        if not texts:
            return []
        # Try provider embeddings first if configured.
        if self.model_name == "provider":
            from app.services.ai_provider_service import AIProviderService
            try:
                vecs = AIProviderService().embed_texts(texts)
                if vecs:
                    return [_normalize(v, self.dimension) for v in vecs]
            except Exception as exc:
                logger.warning("Provider embeddings failed (%s); falling back", exc)

        model = _LocalModelLoader.get()
        if model is not None:
            try:
                emb = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
                return [_normalize(v, self.dimension) for v in np.asarray(emb)]
            except Exception as exc:
                logger.warning("Local model encode failed (%s); falling back", exc)

        return [_hash_embed(t, self.dimension) for t in texts]

    def embed_one(self, text: str) -> np.ndarray:
        return self.embed([text])[0]


embedding_service = EmbeddingService()
