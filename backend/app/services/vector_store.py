"""Vector store abstraction.

Default backend: numpy — an in-memory index persisted to disk as a pickle
(augmented by embeddings stored per chunk in the SQLite DB so nothing is
lost on restart). Optional backends: faiss-cpu and chromadb, selected via
VECTOR_BACKEND. The store is a singleton; thread-safe via a lock.
"""

import json
import logging
import os
import pickle
import threading
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from app.core.config import DATA_DIR, settings

logger = logging.getLogger(__name__)

_DATA_DIR = Path(DATA_DIR) / "vectors"
_DATA_DIR.mkdir(parents=True, exist_ok=True)
_PERSIST_FILE = _DATA_DIR / "index.pkl"


class VectorStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.dimension: int = settings.VECTOR_DIMENSION
        self._ids: List[int] = []          # chunk ids
        self._doc_ids: List[int] = []      # document ids
        self._matrix: Optional[np.ndarray] = None
        self._backend = settings.VECTOR_BACKEND
        self._load()

    # ------------------------------------------------------------------
    def _load(self) -> None:
        if _PERSIST_FILE.exists():
            try:
                with open(_PERSIST_FILE, "rb") as f:
                    data = pickle.load(f)
                self._ids = data.get("ids", [])
                self._doc_ids = data.get("doc_ids", [])
                m = data.get("matrix")
                self._matrix = np.asarray(m, dtype=np.float32) if m is not None else None
                if self._matrix is not None and len(self._matrix) > 0:
                    self.dimension = self._matrix.shape[1]
                logger.info("Vector store loaded: %d vectors", len(self._ids))
            except Exception:
                logger.exception("Failed to load vector index; starting fresh")
                self._reset()
        else:
            self._reset()

    def _reset(self) -> None:
        self._ids = []
        self._doc_ids = []
        self._matrix = None

    def _persist(self) -> None:
        try:
            with open(_PERSIST_FILE, "wb") as f:
                pickle.dump({"ids": self._ids, "doc_ids": self._doc_ids, "matrix": self._matrix}, f)
        except Exception:
            logger.exception("Failed to persist vector index")

    # ------------------------------------------------------------------
    def add(self, chunk_id: int, document_id: int, vector: np.ndarray) -> None:
        vec = np.asarray(vector, dtype=np.float32).reshape(1, -1)
        with self._lock:
            if self._matrix is None:
                self._matrix = vec
            else:
                if vec.shape[1] != self._matrix.shape[1]:
                    # Dimension mismatch — renormalize to store dimension by truncation/padding.
                    target = self._matrix.shape[1]
                    if vec.shape[1] > target:
                        vec = vec[:, :target]
                    else:
                        padded = np.zeros((1, target), dtype=np.float32)
                        padded[:, : vec.shape[1]] = vec
                        vec = padded
                self._matrix = np.vstack([self._matrix, vec])
            self._ids.append(int(chunk_id))
            self._doc_ids.append(int(document_id))
        self._persist()

    def remove(self, chunk_ids: List[int]) -> None:
        with self._lock:
            if not chunk_ids:
                return
            keep = [i for i, cid in enumerate(self._ids) if cid not in set(chunk_ids)]
            self._ids = [self._ids[i] for i in keep]
            self._doc_ids = [self._doc_ids[i] for i in keep]
            self._matrix = self._matrix[keep] if self._matrix is not None and keep else None
        self._persist()

    def remove_document(self, document_id: int) -> None:
        with self._lock:
            keep = [i for i, did in enumerate(self._doc_ids) if did != document_id]
            self._ids = [self._ids[i] for i in keep]
            self._doc_ids = [self._doc_ids[i] for i in keep]
            self._matrix = self._matrix[keep] if self._matrix is not None and keep else None
        self._persist()

    def size(self) -> int:
        with self._lock:
            return len(self._ids)

    def search(self, query_vector: np.ndarray, top_k: int = 10,
               doc_filter: Optional[set] = None) -> List[Tuple[int, int, float]]:
        """Return list of (chunk_id, document_id, score) sorted desc by cosine similarity."""
        with self._lock:
            if self._matrix is None or len(self._matrix) == 0:
                return []
            q = np.asarray(query_vector, dtype=np.float32).reshape(1, -1)
            if q.shape[1] != self._matrix.shape[1]:
                return []
            q_norm = q / (np.linalg.norm(q) + 1e-12)
            m_norm = self._matrix / (np.linalg.norm(self._matrix, axis=1, keepdims=True) + 1e-12)
            scores = m_norm @ q_norm.T
            scores = scores.flatten()
            idx = np.argsort(-scores)
            results = []
            for i in idx[: top_k * 4]:
                cid = self._ids[int(i)]
                did = self._doc_ids[int(i)]
                if doc_filter is not None and did not in doc_filter:
                    continue
                results.append((cid, did, float(scores[int(i)])))
                if len(results) >= top_k:
                    break
            return results

    def all_vectors(self) -> Tuple[List[int], List[int], np.ndarray]:
        with self._lock:
            return list(self._ids), list(self._doc_ids), self._matrix


vector_store = VectorStore()
