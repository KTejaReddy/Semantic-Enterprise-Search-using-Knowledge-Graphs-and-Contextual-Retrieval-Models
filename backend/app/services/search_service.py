"""Hybrid Retrieval Engine.

Combines three retrieval signals and fuses them into one ranked list:

  1. KEYWORD  — token overlap (BM25-flavored) over chunk text.
  2. SEMANTIC — cosine similarity over vector embeddings.
  3. GRAPH    — knowledge-graph reasoning: entities mentioned in the query
                are expanded through their neighbors (Personalized PageRank /
                neighbor boosting), and documents connected to those entities
                are boosted.

Fusion: reciprocal-rank fusion (RRF) with per-signal weights. Each result
carries a score breakdown + matched_by list so the UI can explain *why* a
document ranked where it did. Context expansion rewrites the query with
synonyms/related entities before retrieval.
"""

import logging
import math
import re
import time
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

import numpy as np

from app.core.config import settings
from app.models.document import Document, DocumentChunk
from app.models.graph import Entity
from app.repositories.document_repo import DocumentRepository
from app.repositories.graph_repo import EntityRepository
from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store

logger = logging.getLogger(__name__)

_STOP = set(
    "a an and are as at be but by for from has have in is it its of on or that the to was were will with this these those which what who whom can could should would may might must not no nor so than too very just about into over under again further once here there when where why how all any both each few more most other some such only own same then don now".split()
)
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_ENTITY_TYPE_HINTS = {
    "person": r"\b(who|people|person|employee|staff|team member|engineer|manager|director)\b",
    "department": r"\b(department|team|unit|division|function)\b",
    "project": r"\b(project|initiative|program|workstream|roadmap)\b",
    "policy": r"\b(policy|policies|procedure|compliance|regulation|standard|guideline)\b",
    "technology": r"\b(technology|tech|stack|tool|framework|platform|system)\b",
    "location": r"\b(location|office|city|country|site|campus)\b",
    "org": r"\b(company|organization|firm|institute|agency|vendor|partner)\b",
}


class SearchResult:
    def __init__(self, document_id: int, score: float):
        self.document_id = document_id
        self.score = score
        self.matched_by: List[str] = []
        self.breakdown: Dict[str, float] = {}
        self.snippet = ""
        self.doc: Optional[Document] = None
        self.confidence = 0.0
        self.entities: List[str] = []
        self.related_documents: List[Dict[str, Any]] = []
        self.related_entities: List[Dict[str, Any]] = []


class SearchService:
    # ------------------------------------------------------------------
    def search(self, db, query: str, mode: str = "hybrid", limit: int = 10,
               offset: int = 0, categories: Optional[List[str]] = None,
               doc_types: Optional[List[str]] = None, expand_context: bool = True,
               explain: bool = True, user_id: Optional[int] = None) -> Dict[str, Any]:
        start = time.monotonic()
        query = query.strip()
        doc_repo = DocumentRepository(db)

        expanded = self._expand_query(db, query) if expand_context else query

        # Document-level pre-filter
        docs = doc_repo.search_meta(limit=500)
        if categories:
            docs = [d for d in docs if d.category in categories]
        if doc_types:
            docs = [d for d in docs if d.doc_type in doc_types]
        doc_ids = {d.id for d in docs}
        valid_ids = set()

        signals: Dict[int, Dict[str, float]] = defaultdict(dict)
        matched_by: Dict[int, Set[str]] = defaultdict(set)

        # --- Keyword signal ---------------------------------------------------
        if mode in ("hybrid", "keyword"):
            self._keyword_signal(db, expanded, docs, signals, matched_by, valid_ids)

        # --- Semantic signal --------------------------------------------------
        if mode in ("hybrid", "semantic"):
            self._semantic_signal(db, expanded, doc_ids, signals, matched_by, valid_ids)

        # --- Graph reasoning signal -------------------------------------------
        if mode in ("hybrid", "graph"):
            self._graph_signal(db, expanded, doc_ids, signals, matched_by, valid_ids)

        if mode == "keyword":
            results = self._fuse_keyword(signals, matched_by)
        else:
            results = self._rrf_fuse(signals, matched_by, mode)

        results = [r for r in results if r.document_id in doc_ids]
        total = len(results)
        paged = results[offset : offset + limit]

        # Hydrate documents
        for r in paged:
            r.doc = doc_repo.get(r.document_id)
            if r.doc is None:
                continue
            r.confidence = self._confidence(r)
            r.snippet = self._snippet(r.doc.content, expanded)

        # Enrichment (entities, related docs) only if requested
        if explain:
            for r in paged:
                if r.doc:
                    r.entities = [e.name for e in r.doc.entities[:8]]
                    r.related_documents = self._related_docs(db, r.doc.id)
                    r.related_entities = self._related_entities_for_doc(db, r.doc.id)

        suggestion_entities = self._suggest_entities(db, query)
        latency = int((time.monotonic() - start) * 1000)

        return {
            "query": query,
            "mode": mode,
            "results": [self._serialize(r) for r in paged if r.doc],
            "total": total,
            "latency_ms": latency,
            "suggested_entities": suggestion_entities,
            "expanded_query": expanded if expanded != query else "",
            "explanation": self._explain(query, mode, signals),
        }

    # ------------------------------------------------------------------
    # Signals
    # ------------------------------------------------------------------
    def _tokenize(self, text: str) -> List[str]:
        return [t for t in _TOKEN_RE.findall(text.lower()) if t not in _STOP]

    def _keyword_signal(self, db, query: str, docs: List[Document],
                        signals: Dict[int, Dict[str, float]], matched: Dict[int, Set[str]],
                        valid: Set[int]) -> None:
        q_tokens = self._tokenize(query)
        if not q_tokens:
            return
        df: Counter = Counter()
        doc_tokens: Dict[int, Set[str]] = {}
        for d in docs:
            toks = set(self._tokenize(d.title + " " + (d.content or "")[:8000]))
            doc_tokens[d.id] = toks
            for t in toks:
                df[t] += 1
        n_docs = max(len(docs), 1)
        for d in docs:
            toks = doc_tokens.get(d.id, set())
            overlap = sum(1 for t in q_tokens if t in toks)
            if overlap == 0:
                continue
            idf = sum(math.log(1 + n_docs / (1 + df.get(t, 0))) for t in q_tokens if t in toks)
            tf_weight = overlap / (len(toks) + 5)
            title_bonus = 0.0
            title_toks = set(self._tokenize(d.title))
            if title_toks & set(q_tokens):
                title_bonus = 0.5
            score = idf * tf_weight + title_bonus
            signals[d.id]["keyword"] = round(score, 4)
            matched[d.id].add("keyword")
            valid.add(d.id)

    def _semantic_signal(self, db, query: str, doc_ids: Set[int],
                         signals: Dict[int, Dict[str, float]], matched: Dict[int, Set[str]],
                         valid: Set[int]) -> None:
        q_vec = embedding_service.embed_one(query)
        if np.all(q_vec == 0):
            return
        hits = vector_store.search(q_vec, top_k=60, doc_filter=doc_ids if doc_ids else None)
        # aggregate by document
        doc_scores: Dict[int, float] = {}
        for chunk_id, doc_id, score in hits:
            doc_scores[doc_id] = max(doc_scores.get(doc_id, 0), score)
        for doc_id, score in doc_scores.items():
            signals[doc_id]["semantic"] = round(float(score), 4)
            matched[doc_id].add("semantic")
            valid.add(doc_id)

    def _graph_signal(self, db, query: str, doc_ids: Set[int],
                      signals: Dict[int, Dict[str, float]], matched: Dict[int, Set[str]],
                      valid: Set[int]) -> None:
        ent_repo = EntityRepository(db)
        query_entities = self._match_entities(db, query)
        if not query_entities:
            return
        # Expand through graph neighbors (1-2 hops)
        from app.services.graph_service import graph_service
        neighbor_ids: Set[int] = set(query_entities)
        G = graph_service.build_graph(db)
        for eid in query_entities:
            if eid in G:
                neighbor_ids |= set(G.neighbors(eid))
                for nn in G.neighbors(eid):
                    neighbor_ids |= set(G.neighbors(nn))
        # Build entity-id -> doc mapping
        entity_docs: Dict[int, Set[int]] = {}
        for e in ent_repo.list(limit=2000):
            if e.id in neighbor_ids:
                entity_docs[e.id] = {d.id for d in e.documents}
        # Boost documents connected to matched entities
        for eid in query_entities:
            for did in entity_docs.get(eid, set()):
                if did not in doc_ids:
                    continue
                signals[did]["graph"] = max(signals.get(did, {}).get("graph", 0), 0.85)
                matched[did].add("graph")
                valid.add(did)
        for eid in neighbor_ids - set(query_entities):
            for did in entity_docs.get(eid, set()):
                if did not in doc_ids:
                    continue
                signals[did]["graph"] = max(signals.get(did, {}).get("graph", 0), 0.45)
                matched[did].add("graph")
                valid.add(did)

    # ------------------------------------------------------------------
    # Fusion
    # ------------------------------------------------------------------
    def _rrf_fuse(self, signals: Dict[int, Dict[str, float]], matched: Dict[int, Set[str]],
                  mode: str) -> List[SearchResult]:
        k = 60
        weights = {"hybrid": {"keyword": 1.0, "semantic": 1.0, "graph": 1.2},
                   "semantic": {"semantic": 1.0},
                   "graph": {"graph": 1.0}}
        w = weights.get(mode, weights["hybrid"])
        rank_lists: Dict[str, List[int]] = {}
        for sig in w:
            ordered = sorted(signals.items(), key=lambda kv: -kv[1].get(sig, -1))
            rank_lists[sig] = [doc_id for doc_id, _ in ordered if sig in signals[doc_id]]
        fused: Dict[int, SearchResult] = {}
        for sig, ids in rank_lists.items():
            for rank, doc_id in enumerate(ids):
                r = fused.setdefault(doc_id, SearchResult(doc_id, 0.0))
                score = w[sig] / (k + rank + 1)
                r.score += score
                r.breakdown[sig] = round(score, 4)
        for doc_id, r in fused.items():
            r.matched_by = sorted(matched.get(doc_id, set()))
            r.score = round(r.score, 4)
        return sorted(fused.values(), key=lambda r: -r.score)

    def _fuse_keyword(self, signals: Dict[int, Dict[str, float]], matched: Dict[int, Set[str]]) -> List[SearchResult]:
        results = []
        for doc_id, sigs in signals.items():
            r = SearchResult(doc_id, sigs.get("keyword", 0))
            r.breakdown = {"keyword": sigs.get("keyword", 0)}
            r.matched_by = sorted(matched.get(doc_id, set()))
            results.append(r)
        return sorted(results, key=lambda r: -r.score)

    # ------------------------------------------------------------------
    # Explanation & confidence
    # ------------------------------------------------------------------
    def _confidence(self, r: SearchResult) -> float:
        base = min(r.score * 3.0, 0.99)
        boost = 0.0
        if "graph" in r.matched_by:
            boost += 0.1
        if "semantic" in r.matched_by and "keyword" in r.matched_by:
            boost += 0.05
        return round(min(base + boost, 0.99), 3)

    def _snippet(self, content: str, query: str, length: int = 260) -> str:
        if not content:
            return ""
        toks = set(self._tokenize(query))
        lower = content.lower()
        best_pos = 0
        best_hits = -1
        for m in re.finditer(r"\b[a-z0-9]+\b", lower):
            if m.group(0) in toks:
                window_start = max(0, m.start() - 60)
                window = lower[window_start : m.start() + 200]
                hits = sum(1 for t in toks if t in window)
                if hits > best_hits:
                    best_hits = hits
                    best_pos = m.start()
        if best_hits <= 0:
            best_pos = 0
        start = max(0, best_pos - 40)
        snippet = content[start : start + length]
        if start > 0:
            snippet = "…" + snippet
        if start + length < len(content):
            snippet = snippet + "…"
        return snippet

    def _explain(self, query: str, mode: str, signals: Dict[int, Dict[str, float]]) -> str:
        n = len(signals)
        if mode == "keyword":
            return f"Keyword match over {n} candidate documents using token overlap with the query terms."
        if mode == "semantic":
            return f"Semantic match over {n} candidate documents using dense vector cosine similarity."
        if mode == "graph":
            return f"Graph reasoning: entities in the query were expanded through their knowledge-graph neighbors to surface {n} related documents."
        return (f"Hybrid fusion: keyword overlap + dense vectors + knowledge-graph reasoning were combined "
                f"via reciprocal-rank fusion across {n} candidate documents.")

    # ------------------------------------------------------------------
    # Context expansion & entity matching
    # ------------------------------------------------------------------
    def _expand_query(self, db, query: str) -> str:
        """Add related entity names / type hints to the query for better recall."""
        ql = query.lower()
        parts = [query]
        # Type hints: "find cybersecurity policies" -> add policy-type boost words
        for etype, pattern in _ENTITY_TYPE_HINTS.items():
            if re.search(pattern, ql):
                parts.append(etype)
        # Known entity names that appear in the query → add aliases/related names
        ent_repo = EntityRepository(db)
        for e in ent_repo.search(limit=40):
            if e.name.lower() in ql and len(e.name.split()) > 1:
                aliases = e.aliases or "[]"
                try:
                    import json
                    for a in json.loads(aliases):
                        if a and a.lower() not in ql:
                            parts.append(a)
                except json.JSONDecodeError:
                    pass
        return " ".join(dict.fromkeys(parts))

    def _match_entities(self, db, query: str) -> Set[int]:
        ent_repo = EntityRepository(db)
        ql = query.lower()
        ids = set()
        for e in ent_repo.list(limit=2000):
            if e.name.lower() in ql:
                ids.add(e.id)
        return ids

    def _suggest_entities(self, db, query: str, limit: int = 6) -> List[Dict[str, Any]]:
        ent_repo = EntityRepository(db)
        ql = query.lower()
        results = []
        for e in ent_repo.list(limit=1000):
            if e.name.lower() in ql:
                results.append({
                    "id": e.id, "name": e.name, "type": e.type,
                    "source_count": e.source_count,
                })
        results.sort(key=lambda r: -r["source_count"])
        return results[:limit]

    def _related_docs(self, db, doc_id: int, limit: int = 5) -> List[Dict[str, Any]]:
        from app.repositories.document_repo import DocumentLinkRepository
        from sqlalchemy import or_
        link_repo = DocumentLinkRepository(db)
        links = link_repo.for_document(doc_id)
        doc_repo = DocumentRepository(db)
        out = []
        for l in links[:limit]:
            other_id = l.target_id if l.source_id == doc_id else l.source_id
            other = doc_repo.get(other_id)
            if other:
                out.append({
                    "document_id": other.id,
                    "title": other.title,
                    "relation": l.relation,
                    "strength": l.strength,
                })
        return out

    def _related_entities_for_doc(self, db, doc_id: int, limit: int = 6) -> List[Dict[str, Any]]:
        from app.repositories.document_repo import DocumentRepository
        doc = DocumentRepository(db).get(doc_id)
        if doc is None:
            return []
        return [
            {"id": e.id, "name": e.name, "type": e.type}
            for e in doc.entities[:limit]
        ]

    # ------------------------------------------------------------------
    def search_entities(self, db, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        ent_repo = EntityRepository(db)
        ql = query.lower()
        entities = ent_repo.search(query, limit=limit)
        results = []
        for e in entities:
            score = 0.6
            if ql in e.name.lower():
                score = 0.9
            elif ql in e.normalized_name:
                score = 0.8
            results.append({
                "id": e.id, "name": e.name, "type": e.type,
                "description": e.description, "source_count": e.source_count,
                "degree": e.degree, "score": score,
            })
        results.sort(key=lambda r: -r["score"])
        return results[:limit]

    def _serialize(self, r: SearchResult) -> Dict[str, Any]:
        d = r.doc.to_dict()
        return {
            "document_id": r.document_id,
            "title": r.doc.title,
            "snippet": r.snippet,
            "score": r.score,
            "confidence": r.confidence,
            "matched_by": r.matched_by,
            "score_breakdown": r.breakdown,
            "doc_type": r.doc.doc_type,
            "category": r.doc.category,
            "created_at": d["created_at"],
            "entities": r.entities,
            "related_documents": r.related_documents,
            "related_entities": r.related_entities,
        }


search_service = SearchService()
