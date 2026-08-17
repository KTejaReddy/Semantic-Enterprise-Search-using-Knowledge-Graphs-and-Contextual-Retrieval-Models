"""Document, chunk, topic, version, duplicate repositories."""

import json
from typing import Any, Dict, List, Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.document import (
    Document, DocumentChunk, DocumentLink, DocumentTopic, DocumentVersion, DuplicateGroup
)
from app.repositories.base import BaseRepository


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, db: Session):
        super().__init__(db, Document)

    def search_meta(self, q: str = "", category: str = "", doc_type: str = "",
                    status: str = "", limit: int = 100, offset: int = 0,
                    sort_by: str = "created_at", sort_desc: bool = True,
                    include_deleted: bool = False) -> List[Document]:
        stmt = select(Document)
        if not include_deleted:
            stmt = stmt.where(Document.is_deleted.is_(False))
        if q:
            like = f"%{q}%"
            stmt = stmt.where(
                or_(Document.title.ilike(like), Document.description.ilike(like), Document.content.ilike(like))
            )
        if category:
            stmt = stmt.where(Document.category == category)
        if doc_type:
            stmt = stmt.where(Document.doc_type == doc_type)
        if status:
            stmt = stmt.where(Document.status == status)
        col = getattr(Document, sort_by, Document.created_at)
        stmt = stmt.order_by(col.desc() if sort_desc else col.asc())
        stmt = stmt.limit(limit).offset(offset)
        return list(self.db.execute(stmt).scalars().all())

    def count_filtered(self, q: str = "", category: str = "", doc_type: str = "",
                       status: str = "") -> int:
        stmt = select(func.count()).select_from(Document).where(Document.is_deleted.is_(False))
        if q:
            like = f"%{q}%"
            stmt = stmt.where(
                or_(Document.title.ilike(like), Document.description.ilike(like), Document.content.ilike(like))
            )
        if category:
            stmt = stmt.where(Document.category == category)
        if doc_type:
            stmt = stmt.where(Document.doc_type == doc_type)
        if status:
            stmt = stmt.where(Document.status == status)
        return self.db.scalar(stmt) or 0

    def get_by_hash(self, content_hash: str) -> Optional[Document]:
        return self.db.scalar(select(Document).where(Document.content_hash == content_hash, Document.is_deleted.is_(False)))

    def categories(self) -> List[str]:
        rows = self.db.execute(
            select(Document.category, func.count()).where(Document.is_deleted.is_(False)).group_by(Document.category)
        ).all()
        return [r[0] for r in rows]

    def recent(self, limit: int = 10) -> List[Document]:
        return list(
            self.db.execute(
                select(Document).where(Document.is_deleted.is_(False)).order_by(Document.created_at.desc()).limit(limit)
            ).scalars().all()
        )

    def status_counts(self) -> Dict[str, int]:
        rows = self.db.execute(
            select(Document.status, func.count()).where(Document.is_deleted.is_(False)).group_by(Document.status)
        ).all()
        return {r[0]: r[1] for r in rows}


class DocumentChunkRepository(BaseRepository[DocumentChunk]):
    def __init__(self, db: Session):
        super().__init__(db, DocumentChunk)

    def for_document(self, doc_id: int) -> List[DocumentChunk]:
        return list(
            self.db.execute(
                select(DocumentChunk).where(DocumentChunk.document_id == doc_id).order_by(DocumentChunk.chunk_index)
            ).scalars().all()
        )

    def delete_for_document(self, doc_id: int) -> None:
        chunks = self.for_document(doc_id)
        for c in chunks:
            self.db.delete(c)
        self.db.commit()


class DocumentTopicRepository(BaseRepository[DocumentTopic]):
    def __init__(self, db: Session):
        super().__init__(db, DocumentTopic)

    def get_by_name(self, name: str) -> Optional[DocumentTopic]:
        return self.db.scalar(select(DocumentTopic).where(DocumentTopic.name == name))

    def list_top(self, limit: int = 20) -> List[DocumentTopic]:
        return list(self.db.execute(select(DocumentTopic).order_by(DocumentTopic.id.desc()).limit(limit)).scalars().all())


class DocumentLinkRepository(BaseRepository[DocumentLink]):
    def __init__(self, db: Session):
        super().__init__(db, DocumentLink)

    def for_document(self, doc_id: int) -> List[DocumentLink]:
        return list(
            self.db.execute(
                select(DocumentLink).where(
                    or_(DocumentLink.source_id == doc_id, DocumentLink.target_id == doc_id)
                )
            ).scalars().all()
        )

    def delete_for_document(self, doc_id: int) -> None:
        links = self.for_document(doc_id)
        for l in links:
            self.db.delete(l)
        self.db.commit()


class DuplicateGroupRepository(BaseRepository[DuplicateGroup]):
    def __init__(self, db: Session):
        super().__init__(db, DuplicateGroup)

    def list_all(self, limit: int = 100) -> List[DuplicateGroup]:
        return list(self.db.execute(select(DuplicateGroup).order_by(DuplicateGroup.similarity.desc()).limit(limit)).scalars().all())

    def get_by_key(self, key: str) -> Optional[DuplicateGroup]:
        return self.db.scalar(select(DuplicateGroup).where(DuplicateGroup.group_key == key))


class DocumentVersionRepository(BaseRepository[DocumentVersion]):
    def __init__(self, db: Session):
        super().__init__(db, DocumentVersion)

    def for_document(self, doc_id: int) -> List[DocumentVersion]:
        return list(
            self.db.execute(
                select(DocumentVersion).where(DocumentVersion.document_id == doc_id).order_by(DocumentVersion.version_number.desc())
            ).scalars().all()
        )
