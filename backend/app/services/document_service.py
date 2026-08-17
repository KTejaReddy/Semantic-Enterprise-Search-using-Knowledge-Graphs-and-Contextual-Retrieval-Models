"""Document service.

Owns the ingestion pipeline:
  upload -> text extraction -> hash/dedup -> chunking -> entity & relation
  extraction -> knowledge graph upsert -> embeddings -> vector index ->
  topic clustering -> document links -> timeline events -> notifications.

Each step is idempotent and reports progress through a TaskJob.
"""

import hashlib
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from app.core.config import settings
from app.core.events import DomainEvent, event_bus
from app.core.exceptions import NotFoundError, ValidationError
from app.models.document import (
    Document, DocumentChunk, DocumentLink, DocumentTopic, DocumentVersion, DuplicateGroup
)
from app.models.graph import Entity, Relationship
from app.models.system import KnowledgeTimelineEvent, TaskJob
from app.repositories.document_repo import (
    DocumentChunkRepository, DocumentLinkRepository, DocumentRepository,
    DocumentTopicRepository, DocumentVersionRepository, DuplicateGroupRepository
)
from app.repositories.graph_repo import EntityRepository, RelationshipRepository
from app.repositories.system_repo import TaskJobRepository, TimelineRepository
from app.services.embedding_service import embedding_service
from app.services.extraction_service import extraction_service
from app.services.vector_store import vector_store

logger = logging.getLogger(__name__)

MAX_CONTENT_CHARS = 500_000


class DocumentService:
    # ------------------------------------------------------------------
    # Text extraction
    # ------------------------------------------------------------------
    def extract_text(self, file_path: str, mime_type: str = "") -> str:
        ext = Path(file_path).suffix.lower()
        try:
            if ext == ".pdf":
                return self._extract_pdf(file_path)
            if ext == ".docx":
                return self._extract_docx(file_path)
            if ext in (".xlsx", ".xls"):
                return self._extract_xlsx(file_path)
            if ext in (".pptx", ".ppt"):
                return self._extract_pptx(file_path)
            if ext in (".csv",):
                return self._extract_csv(file_path)
            if ext in (".md", ".txt", ".text", ".eml", ".json", ".html", ".htm", ".xml"):
                return Path(file_path).read_text(encoding="utf-8", errors="ignore")
            # Fallback: try to read as text
            return Path(file_path).read_text(encoding="utf-8", errors="ignore")
        except Exception as exc:
            logger.warning("Text extraction failed for %s (%s)", file_path, exc)
            # Last-resort binary read
            try:
                return Path(file_path).read_text(encoding="utf-8", errors="ignore")[:MAX_CONTENT_CHARS]
            except Exception:
                return ""

    def _extract_pdf(self, path: str) -> str:
        from pypdf import PdfReader
        reader = PdfReader(path)
        pages = []
        for page in reader.pages[:200]:
            try:
                pages.append(page.extract_text() or "")
            except Exception:
                continue
        return "\n\n".join(pages)[:MAX_CONTENT_CHARS]

    def _extract_docx(self, path: str) -> str:
        import docx
        doc = docx.Document(path)
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return "\n".join(parts)[:MAX_CONTENT_CHARS]

    def _extract_xlsx(self, path: str) -> str:
        import openpyxl
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        parts = []
        for ws in wb.worksheets[:10]:
            for row in ws.iter_rows(values_only=True):
                cells = [str(c) for c in row if c is not None]
                if cells:
                    parts.append(" | ".join(cells))
        return "\n".join(parts)[:MAX_CONTENT_CHARS]

    def _extract_pptx(self, path: str) -> str:
        from pptx import Presentation
        prs = Presentation(path)
        parts = []
        for slide in prs.slides[:200]:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    parts.append(shape.text.strip())
        return "\n\n".join(parts)[:MAX_CONTENT_CHARS]

    def _extract_csv(self, path: str) -> str:
        import csv
        rows = []
        with open(path, newline="", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                if i > 2000:
                    break
                rows.append(" | ".join(row))
        return "\n".join(rows)[:MAX_CONTENT_CHARS]

    # ------------------------------------------------------------------
    # Pipeline
    # ------------------------------------------------------------------
    def process_document(self, doc_id: int, job_id: Optional[int] = None,
                         user_id: Optional[int] = None, method: Optional[str] = None) -> Document:
        db = self._session()
        try:
            doc_repo = DocumentRepository(db)
            doc = doc_repo.get(doc_id)
            if doc is None:
                raise NotFoundError("Document not found")
            self._set_job(job_id, 0.05, "Reading document content")

            # Reuse cached text if already extracted (e.g. content provided)
            content = doc.content or self.extract_text(doc.file_path, doc.mime_type)
            if not content.strip():
                doc.status = "failed"
                doc.processing_error = "No extractable text found in the document."
                doc_repo.db.commit()
                self._set_job(job_id, 1.0, "Failed: no text extracted")
                return doc
            doc.content = content[:MAX_CONTENT_CHARS]
            doc.content_hash = hashlib.sha256(doc.content.encode()).hexdigest()[:32]
            self._set_job(job_id, 0.15, "Text extracted, chunking")

            # Chunk
            chunks = self._chunk_text(content)
            self._replace_chunks(db, doc_id, chunks)
            self._set_job(job_id, 0.3, f"Created {len(chunks)} chunks, extracting entities")

            # Entity & relationship extraction
            extraction = extraction_service.extract(content, doc_id, method)
            entity_map = self._upsert_entities(db, doc_id, extraction.entities, extraction.relationships, user_id)
            self._set_job(job_id, 0.5, f"Extracted {len(entity_map)} entities and {len(extraction.relationships)} relationships")

            # Embeddings
            self._set_job(job_id, 0.6, "Generating embeddings")
            self._embed_chunks(db, doc_id, chunks)

            # Topics
            self._set_job(job_id, 0.7, "Clustering topics")
            topics = self._assign_topics(db, doc_id, content)

            # Duplicate detection
            dup = self._detect_duplicates(db, doc_id)

            # Document links
            self._link_documents(db, doc_id)

            # Timeline
            self._add_timeline(db, doc_id, doc.title, len(entity_map), user_id)

            doc.status = "processed"
            doc.processing_error = ""
            doc.embedding_model = settings.EMBEDDING_MODEL
            db.commit()
            self._set_job(job_id, 1.0, "Document processed successfully")

            event_bus.publish(
                "document.processed",
                {"document_id": doc_id, "title": doc.title, "user_id": user_id},
            )
            return doc
        finally:
            db.close()

    def _session(self):
        from app.db.session import SessionLocal
        return SessionLocal()

    def _set_job(self, job_id: Optional[int], progress: float, message: str) -> None:
        if not job_id:
            return
        try:
            db = self._session()
            try:
                TaskJobRepository(db).update_progress(job_id, progress, message)
            finally:
                db.close()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Chunking
    # ------------------------------------------------------------------
    def _chunk_text(self, text: str, chunk_size: int = 1200, overlap: int = 200) -> List[str]:
        text = re.sub(r"\n{3,}", "\n\n", text)
        if len(text) <= chunk_size:
            return [text] if text.strip() else []
        chunks: List[str] = []
        sentences = re.split(r"(?<=[.!?])\s+|\n{2,}", text)
        current = ""
        for sent in sentences:
            if len(current) + len(sent) + 1 > chunk_size and current:
                chunks.append(current.strip())
                # overlap: carry the tail of the current chunk
                tail = current[-overlap:] if len(current) > overlap else current
                current = tail + " " + sent
            else:
                current = (current + " " + sent).strip() if current else sent
        if current.strip():
            chunks.append(current.strip())
        return [c for c in chunks if c.strip()][:400]

    def _replace_chunks(self, db, doc_id: int, chunks: List[str]) -> None:
        repo = DocumentChunkRepository(db)
        repo.delete_for_document(doc_id)
        for i, chunk in enumerate(chunks):
            db.add(DocumentChunk(
                document_id=doc_id,
                chunk_index=i,
                content=chunk,
                token_count=max(1, len(chunk.split())),
            ))
        db.commit()

    # ------------------------------------------------------------------
    # Entities
    # ------------------------------------------------------------------
    def _upsert_entities(self, db, doc_id: int, entities: List[Dict],
                         relationships: List[Dict], user_id: Optional[int]) -> Dict[str, int]:
        ent_repo = EntityRepository(db)
        rel_repo = RelationshipRepository(db)
        entity_map: Dict[str, int] = {}
        new_entities = 0

        for e in entities:
            name = str(e.get("name", "")).strip()
            if not name:
                continue
            existing = ent_repo.get_by_name(name)
            if existing is None:
                existing = Entity(
                    name=name,
                    normalized_name=name.lower(),
                    type=str(e.get("type", "topic")),
                    description=str(e.get("description", "")),
                    aliases=json.dumps(e.get("aliases", [])),
                    confidence=float(e.get("confidence", 0.6)),
                    source_count=1,
                )
                db.add(existing)
                db.flush()
                new_entities += 1
            else:
                existing.source_count += 1
                existing.confidence = max(existing.confidence, float(e.get("confidence", 0.6)))
                if e.get("description") and not existing.description:
                    existing.description = str(e.get("description", ""))
            # link to document
            if existing not in db.new and doc_id not in [d.id for d in existing.documents]:
                existing.documents.append(DocumentRepository(db).get(doc_id))
            entity_map[existing.name.lower()] = existing.id

        db.flush()
        # Relationships
        for r in relationships:
            src = entity_map.get(str(r.get("source", "")).lower())
            dst = entity_map.get(str(r.get("target", "")).lower())
            if not src or not dst or src == dst:
                continue
            rtype = str(r.get("type", "related_to"))
            existing = rel_repo.existing(src, dst, rtype)
            if existing is None:
                db.add(Relationship(
                    source_id=src,
                    target_id=dst,
                    type=rtype,
                    label=rtype.replace("_", " "),
                    weight=float(r.get("weight", 1.0)),
                    confidence=float(r.get("confidence", 0.6)),
                    evidence=str(r.get("evidence", "")),
                    source_document_id=doc_id,
                ))
        db.commit()
        return entity_map

    # ------------------------------------------------------------------
    # Embeddings
    # ------------------------------------------------------------------
    def _embed_chunks(self, db, doc_id: int, chunks: List[str]) -> None:
        vectors = embedding_service.embed(chunks)
        chunk_repo = DocumentChunkRepository(db)
        stored = chunk_repo.for_document(doc_id)
        vector_store.remove_document(doc_id)
        for chunk, vec in zip(stored, vectors):
            vector_store.add(chunk.id, doc_id, vec)

    # ------------------------------------------------------------------
    # Topics
    # ------------------------------------------------------------------
    def _assign_topics(self, db, doc_id: int, content: str) -> List[DocumentTopic]:
        topic_repo = DocumentTopicRepository(db)
        doc_repo = DocumentRepository(db)
        doc = doc_repo.get(doc_id)
        if doc is None:
            return []
        keywords = self._keyword_signature(content)
        topics = []
        for kw in keywords[:3]:
            topic = topic_repo.get_by_name(kw)
            if topic is None:
                topic = DocumentTopic(name=kw, keywords=json.dumps(keywords[:8]))
                db.add(topic)
                db.flush()
            if topic not in doc.topics:
                doc.topics.append(topic)
            topics.append(topic)
        db.commit()
        return topics

    def _keyword_signature(self, text: str, top: int = 8) -> List[str]:
        from collections import Counter
        words = re.findall(r"[A-Za-z][A-Za-z'\-]{2,}", text.lower())
        stop = {"the", "and", "for", "with", "this", "that", "from", "have", "will", "are",
                "was", "were", "has", "had", "our", "your", "their", "its", "into", "within",
                "should", "must", "can", "may", "also", "than", "then", "such", "which"}
        counts = Counter(w for w in words if w not in stop and len(w) > 3)
        return [w for w, _ in counts.most_common(top)]

    # ------------------------------------------------------------------
    # Duplicates
    # ------------------------------------------------------------------
    def _detect_duplicates(self, db, doc_id: int) -> Optional[DuplicateGroup]:
        doc_repo = DocumentRepository(db)
        doc = doc_repo.get(doc_id)
        if doc is None or not doc.content:
            return None
        candidate = doc_repo.get_by_hash(doc.content_hash)
        if candidate and candidate.id != doc_id:
            key = f"hash-{doc.content_hash}"
            repo = DuplicateGroupRepository(db)
            group = repo.get_by_key(key)
            doc_ids = [candidate.id, doc_id]
            if group is None:
                group = DuplicateGroup(group_key=key, documents=json.dumps(doc_ids), similarity=1.0)
                db.add(group)
                db.commit()
            return group
        return None

    # ------------------------------------------------------------------
    # Links
    # ------------------------------------------------------------------
    def _link_documents(self, db, doc_id: int) -> None:
        """Link this document to topically similar processed documents."""
        link_repo = DocumentLinkRepository(db)
        doc_repo = DocumentRepository(db)
        doc = doc_repo.get(doc_id)
        if doc is None or not doc.content:
            return
        others = [d for d in doc_repo.recent(50) if d.id != doc_id and d.status == "processed" and d.content]
        if not others:
            return
        sig = set(self._keyword_signature(doc.content, 30))
        scored = []
        for other in others:
            other_sig = set(self._keyword_signature(other.content, 30))
            inter = len(sig & other_sig)
            if inter > 0:
                union = len(sig | other_sig) or 1
                scored.append((other.id, inter / union))
        scored.sort(key=lambda x: -x[1])
        for other_id, sim in scored[:5]:
            if sim < 0.15:
                continue
            existing = link_repo.for_document(doc_id)
            already = any((l.source_id == doc_id and l.target_id == other_id) or
                          (l.source_id == other_id and l.target_id == doc_id) for l in existing)
            if not already:
                db.add(DocumentLink(source_id=doc_id, target_id=other_id, relation="related",
                                    strength=sim, reason="Shared topics"))
        db.commit()

    def _add_timeline(self, db, doc_id: int, title: str, entity_count: int, user_id: Optional[int]) -> None:
        db.add(KnowledgeTimelineEvent(
            entity_name=title,
            event_type="document",
            title=f"Document ingested: {title}",
            description=f"Ingested with {entity_count} entities extracted.",
            document_id=doc_id,
        ))
        db.commit()

    # ------------------------------------------------------------------
    # Versioning
    # ------------------------------------------------------------------
    def create_version(self, doc_id: int, content: str, change_summary: str = "",
                       title: Optional[str] = None, user_id: Optional[int] = None) -> DocumentVersion:
        db = self._session()
        try:
            doc_repo = DocumentRepository(db)
            doc = doc_repo.get_or_404(doc_id)
            version = DocumentVersion(
                document_id=doc_id,
                version_number=doc.version,
                title=doc.title,
                content=doc.content,
                change_summary=change_summary,
                created_by=user_id,
            )
            db.add(version)
            doc.version += 1
            if title:
                doc.title = title
            if content:
                doc.content = content[:MAX_CONTENT_CHARS]
            doc.status = "processing"
            db.commit()
            version_id = version.id
            db.close()
            self.process_document(doc_id, user_id=user_id)
            db = self._session()
            return DocumentVersionRepository(db).get(version_id)
        finally:
            db.close()

    def get_version_history(self, doc_id: int) -> List[DocumentVersion]:
        db = self._session()
        try:
            return DocumentVersionRepository(db).for_document(doc_id)
        finally:
            db.close()


document_service = DocumentService()
