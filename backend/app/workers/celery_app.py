"""Celery application & tasks.

When USE_CELERY is enabled (production), document processing and other
heavy jobs dispatch to the worker. The platform still works without
Celery: the API falls back to in-process background threads.
"""

import logging

from celery import Celery

from app.core.config import settings

logger = logging.getLogger(__name__)

celery_app = Celery(
    "ses",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_max_tasks_per_child=200,
    broker_connection_retry_on_startup=True,
)


@celery_app.task(name="ses.documents.process")
def process_document_task(doc_id: int, job_id: int | None = None, user_id: int | None = None) -> dict:
    """Process a document through the ingestion pipeline."""
    from app.services.document_service import document_service

    logger.info("Processing document %s (job %s)", doc_id, job_id)
    doc = document_service.process_document(doc_id, job_id=job_id, user_id=user_id)
    return {"document_id": doc_id, "status": doc.status, "entities": len(doc.entities)}


@celery_app.task(name="ses.embeddings.rebuild")
def rebuild_embeddings_task() -> dict:
    """Re-embed all processed documents (after model change)."""
    from app.db.session import SessionLocal
    from app.repositories.document_repo import DocumentRepository
    from app.services.document_service import document_service

    db = SessionLocal()
    try:
        docs = [d for d in DocumentRepository(db).search_meta(limit=5000) if d.status == "processed"]
        count = 0
        for doc in docs:
            document_service.process_document(doc.id)
            count += 1
        return {"reprocessed": count}
    finally:
        db.close()


def dispatch_document_processing(doc_id: int, job_id: int | None = None, user_id: int | None = None) -> None:
    """Dispatch to Celery if enabled; otherwise run inline in a thread."""
    if settings.USE_CELERY:
        process_document_task.delay(doc_id, job_id, user_id)
    else:
        import threading

        from app.services.document_service import document_service

        threading.Thread(
            target=document_service.process_document,
            args=(doc_id,),
            kwargs={"job_id": job_id, "user_id": user_id},
            daemon=True,
        ).start()
