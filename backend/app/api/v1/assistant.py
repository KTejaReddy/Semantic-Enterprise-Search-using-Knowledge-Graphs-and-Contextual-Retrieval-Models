"""AI Assistant routes: ask, summarize, extract."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.assistant import (
    AnswerResponse, AskRequest, ExtractionRequest, ExtractionResponse,
    SummaryRequest, SummaryResponse
)
from app.services.assistant_service import assistant_service
from app.services.extraction_service import extraction_service
from app.services.document_service import document_service

router = APIRouter(prefix="/assistant", tags=["assistant"])


@router.post("/ask", response_model=AnswerResponse)
def ask(
    body: AskRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    conv = [m.model_dump() for m in body.conversation]
    return assistant_service.ask(
        db,
        body.question,
        conversation=conv,
        use_rag=body.use_rag,
        top_k=body.top_k,
        provider_id=body.provider_id,
        model=body.model,
        mode=body.mode,
        user_id=user.id,
    )


@router.post("/summarize", response_model=SummaryResponse)
def summarize(
    body: SummaryRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return assistant_service.summarize(
        db, body.document_id, style=body.style,
        provider_id=body.provider_id, user_id=user.id,
    )


@router.post("/extract", response_model=ExtractionResponse)
def extract(
    body: ExtractionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from app.repositories.document_repo import DocumentRepository
    doc = DocumentRepository(db).get_or_404(body.document_id)
    result = extraction_service.extract(doc.content or "", doc.id, body.method)
    return {
        "document_id": doc.id,
        "entities": result.entities,
        "relationships": result.relationships,
        "method": body.method,
        "entity_count": len(result.entities),
        "relationship_count": len(result.relationships),
    }
