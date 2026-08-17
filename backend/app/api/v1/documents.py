"""Document management routes: upload, CRUD, processing, versions, topics, duplicates."""

import json
import shutil
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.config import settings
from app.core.exceptions import NotFoundError, ValidationError
from app.core.security import generate_token
from app.db.session import get_db
from app.models.document import Document, DocumentVersion
from app.models.user import User
from app.repositories.document_repo import (
    DocumentLinkRepository, DocumentRepository, DocumentTopicRepository,
    DuplicateGroupRepository, DocumentVersionRepository
)
from app.repositories.system_repo import TaskJobRepository
from app.schemas.common import Paginated
from app.schemas.document import (
    ChunkOut, DocumentCreate, DocumentOut, DocumentUpdate, LinkCreate,
    TopicOut, VersionCreate, VersionOut
)
from app.services.document_service import document_service

router = APIRouter(prefix="/documents", tags=["documents"])


def _save_upload(file: UploadFile) -> str:
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    token = generate_token(8)
    ext = Path(file.filename or "file").suffix or ".txt"
    path = upload_dir / f"{token}{ext}"
    size = 0
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    with open(path, "wb") as out:
        while True:
            chunk = file.file.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                out.close()
                path.unlink(missing_ok=True)
                raise ValidationError(f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit")
            out.write(chunk)
    return str(path), size


@router.post("/upload", response_model=DocumentOut)
def upload_document(
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    category: str = Form("general"),
    description: str = Form(""),
    author: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("documents.write")),
):
    path, size = _save_upload(file)
    ext = Path(file.filename or "").suffix.lower().lstrip(".")
    doc = Document(
        title=title or (file.filename or "Untitled"),
        description=description,
        category=category,
        doc_type=ext or "text",
        file_path=path,
        file_name=file.filename or "",
        file_size=size,
        mime_type=file.content_type or "",
        author=author,
        source="upload",
        status="uploaded",
        created_by=user.id,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    # Start async processing
    job = TaskJobRepository(db).create(task_name="document.process", status="queued",
                                       message="Queued for processing", created_by=user.id)
    _process_async(doc.id, job.id, user.id)
    return doc.to_dict()


def _process_async(doc_id: int, job_id: int, user_id: int) -> None:
    from app.workers.celery_app import dispatch_document_processing
    dispatch_document_processing(doc_id, job_id, user_id)


@router.post("/create", response_model=DocumentOut)
def create_document(
    body: DocumentCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("documents.write")),
):
    doc = Document(
        title=body.title,
        description=body.description,
        category=body.category,
        doc_type=body.doc_type,
        content=body.content,
        author=body.author,
        source=body.source,
        is_public=body.is_public,
        created_by=user.id,
        status="uploaded",
        metadata_json=json.dumps(body.metadata or {}),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    job = TaskJobRepository(db).create(task_name="document.process", status="queued", created_by=user.id)
    _process_async(doc.id, job.id, user.id)
    return doc.to_dict()


@router.get("", response_model=Paginated[DocumentOut])
def list_documents(
    q: str = "",
    category: str = "",
    doc_type: str = "",
    status: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: str = "created_at",
    sort_desc: bool = True,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    repo = DocumentRepository(db)
    items = repo.search_meta(q, category, doc_type, status, page_size, (page - 1) * page_size, sort_by, sort_desc)
    total = repo.count_filtered(q, category, doc_type, status)
    pages = max(1, (total + page_size - 1) // page_size)
    return {
        "items": [d.to_dict() for d in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }


@router.get("/filters")
def filter_options(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    repo = DocumentRepository(db)
    return {
        "categories": repo.categories(),
        "types": ["pdf", "docx", "pptx", "xlsx", "csv", "md", "txt", "email", "image", "text"],
        "statuses": ["uploaded", "processing", "processed", "failed"],
    }


@router.get("/topics")
def list_topics(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return [t.to_dict() for t in DocumentTopicRepository(db).list_top(50)]


@router.get("/duplicates")
def list_duplicates(db: Session = Depends(get_db),
                    _: User = Depends(require_permission("documents.read"))):
    groups = DuplicateGroupRepository(db).list_all()
    repo = DocumentRepository(db)
    out = []
    for g in groups:
        docs = []
        for did in g.to_dict()["documents"]:
            d = repo.get(int(did))
            if d:
                docs.append({"id": d.id, "title": d.title, "doc_type": d.doc_type})
        out.append({"id": g.id, "documents": docs, "similarity": g.similarity,
                    "created_at": g.created_at.isoformat() if g.created_at else None})
    return out


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: int, include_content: bool = True,
                 db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    doc = DocumentRepository(db).get_or_404(doc_id)
    return doc.to_dict(include_content=include_content)


@router.patch("/{doc_id}", response_model=DocumentOut)
def update_document(doc_id: int, body: DocumentUpdate, db: Session = Depends(get_db),
                    user: User = Depends(require_permission("documents.write"))):
    repo = DocumentRepository(db)
    doc = repo.get_or_404(doc_id)
    updates = body.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if v is not None:
            setattr(doc, k, v)
    db.commit()
    db.refresh(doc)
    return doc.to_dict()


@router.delete("/{doc_id}")
def delete_document(doc_id: int, db: Session = Depends(get_db),
                    user: User = Depends(require_permission("documents.delete"))):
    repo = DocumentRepository(db)
    doc = repo.get_or_404(doc_id)
    from app.services.vector_store import vector_store
    vector_store.remove_document(doc_id)
    doc.is_deleted = True
    db.commit()
    return {"message": "Document deleted"}


@router.post("/{doc_id}/process")
def reprocess(doc_id: int, method: str = Query("rules"),
              db: Session = Depends(get_db),
              user: User = Depends(require_permission("documents.write"))):
    repo = DocumentRepository(db)
    doc = repo.get_or_404(doc_id)
    doc.status = "processing"
    db.commit()
    job = TaskJobRepository(db).create(task_name="document.reprocess", created_by=user.id)
    _process_async(doc_id, job.id, user.id)
    return {"message": "Reprocessing started", "job_id": job.id}


@router.get("/{doc_id}/chunks")
def get_chunks(doc_id: int, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    DocumentRepository(db).get_or_404(doc_id)
    from app.repositories.document_repo import DocumentChunkRepository
    return [c.to_dict() for c in DocumentChunkRepository(db).for_document(doc_id)]


@router.get("/{doc_id}/versions")
def get_versions(doc_id: int, db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    DocumentRepository(db).get_or_404(doc_id)
    return [v.to_dict() for v in document_service.get_version_history(doc_id)]


@router.post("/{doc_id}/versions")
def create_version(doc_id: int, body: VersionCreate, db: Session = Depends(get_db),
                   user: User = Depends(require_permission("documents.write"))):
    v = document_service.create_version(doc_id, body.content, body.change_summary,
                                        title=body.title, user_id=user.id)
    return v.to_dict()


@router.get("/{doc_id}/links")
def get_links(doc_id: int, db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    DocumentRepository(db).get_or_404(doc_id)
    return [l.to_dict() for l in DocumentLinkRepository(db).for_document(doc_id)]


@router.post("/{doc_id}/links")
def create_link(doc_id: int, body: LinkCreate, db: Session = Depends(get_db),
                user: User = Depends(require_permission("documents.write"))):
    from app.repositories.document_repo import DocumentLinkRepository
    link_repo = DocumentLinkRepository(db)
    target = DocumentRepository(db).get(body.target_id)
    if target is None:
        raise NotFoundError("Target document not found")
    link = DocumentLink(source_id=doc_id, target_id=body.target_id, relation=body.relation,
                        strength=body.strength, reason=body.reason)
    db.add(link)
    db.commit()
    return link.to_dict()
