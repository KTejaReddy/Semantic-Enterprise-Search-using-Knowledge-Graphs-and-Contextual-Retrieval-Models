"""AI integrations routes — provider CRUD, prompt studio, model manager, inference logs."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_permission
from app.core.exceptions import NotFoundError, ValidationError
from app.core.security import decrypt_secret, encrypt_secret, mask_secret
from app.db.session import get_db
from app.models.ai import AIProvider, EmbeddingModel, InferenceLog, PromptRun, PromptTemplate
from app.models.user import User
from app.repositories.ai_repo import (
    AIProviderRepository, EmbeddingModelRepository, InferenceLogRepository,
    PromptRepository, PromptRunRepository
)
from app.schemas.ai import (
    EmbeddingModelCreate, EmbeddingModelUpdate, PromptCreate, PromptRunRequest,
    PromptRunResponse, PromptUpdate, ProviderCreate, ProviderTestRequest,
    ProviderTestResponse, ProviderUpdate
)
from app.services.ai_provider_service import AIProviderService, PROVIDER_DEFAULTS
from app.services.audit_service_proxy import audit

router = APIRouter(prefix="/ai", tags=["ai"])


# ---------------------------------------------------------------------------
# Providers
# ---------------------------------------------------------------------------
@router.get("/providers")
def list_providers(db: Session = Depends(get_db),
                   user: User = Depends(require_permission("ai.providers.read"))):
    return [p.to_dict() for p in AIProviderRepository(db).list_active()]


@router.get("/providers/all")
def list_all_providers(db: Session = Depends(get_db),
                       user: User = Depends(require_permission("ai.providers.read"))):
    return [p.to_dict() for p in AIProviderRepository(db).list(limit=100)]


@router.get("/providers/types")
def provider_types(user: User = Depends(get_current_user)):
    return [
        {"type": k, **{kk: vv for kk, vv in v.items() if kk != "models"}}
        for k, v in PROVIDER_DEFAULTS.items()
    ]


@router.post("/providers")
def create_provider(body: ProviderCreate, db: Session = Depends(get_db),
                    user: User = Depends(require_permission("ai.providers.write"))):
    repo = AIProviderRepository(db)
    if body.is_default:
        repo.clear_default()
    defaults = PROVIDER_DEFAULTS.get(body.provider_type, {})
    encrypted = encrypt_secret(body.api_key) if body.api_key else ""
    p = AIProvider(
        name=body.name,
        provider_type=body.provider_type,
        base_url=body.base_url or defaults.get("base_url", ""),
        api_key_encrypted=encrypted,
        api_key_masked=mask_secret(body.api_key) if body.api_key else "",
        is_default=body.is_default,
        is_active=body.is_active,
        supports_chat=body.supports_chat,
        supports_embeddings=body.supports_embeddings,
        supports_vision=body.supports_vision,
        config_json=json.dumps(body.config or {}),
        created_by=user.id,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    audit(db, user.id, user.email, "ai.provider.create", "provider", p.id, {"name": body.name})
    return p.to_dict()


@router.patch("/providers/{provider_id}")
def update_provider(provider_id: int, body: ProviderUpdate, db: Session = Depends(get_db),
                    user: User = Depends(require_permission("ai.providers.write"))):
    repo = AIProviderRepository(db)
    p = repo.get_or_404(provider_id)
    if body.is_default:
        repo.clear_default()
        p.is_default = True
    elif body.is_default is False:
        p.is_default = False
    if body.name is not None:
        p.name = body.name
    if body.base_url is not None:
        p.base_url = body.base_url
    if body.api_key:
        p.api_key_encrypted = encrypt_secret(body.api_key)
        p.api_key_masked = mask_secret(body.api_key)
    if body.is_active is not None:
        p.is_active = body.is_active
    if body.supports_chat is not None:
        p.supports_chat = body.supports_chat
    if body.supports_embeddings is not None:
        p.supports_embeddings = body.supports_embeddings
    if body.supports_vision is not None:
        p.supports_vision = body.supports_vision
    if body.config is not None:
        p.config_json = json.dumps(body.config)
    db.commit()
    db.refresh(p)
    audit(db, user.id, user.email, "ai.provider.update", "provider", p.id)
    return p.to_dict()


@router.delete("/providers/{provider_id}")
def delete_provider(provider_id: int, db: Session = Depends(get_db),
                    user: User = Depends(require_permission("ai.providers.delete"))):
    AIProviderRepository(db).get_or_404(provider_id)
    AIProviderRepository(db).delete(provider_id)
    audit(db, user.id, user.email, "ai.provider.delete", "provider", provider_id)
    return {"message": "Provider deleted"}


@router.post("/providers/test", response_model=ProviderTestResponse)
def test_provider(body: ProviderTestRequest, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("ai.providers.write"))):
    service = AIProviderService(db)
    return service.test_connection(body.provider_id, body.model)


@router.post("/providers/{provider_id}/toggle")
def toggle_provider(provider_id: int, db: Session = Depends(get_db),
                    user: User = Depends(require_permission("ai.providers.write"))):
    repo = AIProviderRepository(db)
    p = repo.get_or_404(provider_id)
    p.is_active = not p.is_active
    db.commit()
    return p.to_dict()


# ---------------------------------------------------------------------------
# Prompt studio
# ---------------------------------------------------------------------------
@router.get("/prompts")
def list_prompts(purpose: str = "", db: Session = Depends(get_db),
                 user: User = Depends(get_current_user)):
    return [p.to_dict() for p in PromptRepository(db).list_public(user.id, purpose)]


@router.post("/prompts")
def create_prompt(body: PromptCreate, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("ai.prompts.write"))):
    p = PromptTemplate(
        name=body.name, description=body.description, purpose=body.purpose,
        template=body.template, variables=json.dumps(body.variables),
        system_prompt=body.system_prompt, temperature=body.temperature,
        max_tokens=body.max_tokens, provider_id=body.provider_id,
        is_public=body.is_public, created_by=user.id,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p.to_dict()


@router.patch("/prompts/{prompt_id}")
def update_prompt(prompt_id: int, body: PromptUpdate, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("ai.prompts.write"))):
    repo = PromptRepository(db)
    p = repo.get_or_404(prompt_id)
    updates = body.model_dump(exclude_unset=True)
    if "variables" in updates:
        updates["variables"] = json.dumps(updates["variables"])
    for k, v in updates.items():
        if v is not None:
            setattr(p, k, v)
    p.version += 1
    db.commit()
    return p.to_dict()


@router.delete("/prompts/{prompt_id}")
def delete_prompt(prompt_id: int, db: Session = Depends(get_db),
                  user: User = Depends(require_permission("ai.prompts.write"))):
    p = PromptRepository(db).get_or_404(prompt_id)
    if p.is_builtin:
        raise ValidationError("Built-in prompts cannot be deleted")
    PromptRepository(db).delete(prompt_id)
    return {"message": "Prompt deleted"}


@router.post("/prompts/run", response_model=PromptRunResponse)
def run_prompt(body: PromptRunRequest, db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    repo = PromptRepository(db)
    p = repo.get_or_404(body.prompt_id)
    provider_id = body.provider_id or p.provider_id
    from app.services.ai_provider_service import AIProviderService
    service = AIProviderService(db)
    provider = service.get_provider(provider_id)
    if provider is None:
        raise NotFoundError("No AI provider configured — add one in Settings → AI Providers")

    # Render template
    rendered = p.template
    for k, v in (body.variables or {}).items():
        rendered = rendered.replace("{" + k + "}", str(v))
    import time
    start = time.monotonic()
    output = service.chat(
        provider_id=provider.id,
        messages=([{"role": "system", "content": p.system_prompt}] if p.system_prompt else []) + [
            {"role": "user", "content": rendered}
        ],
        model=body.model,
        temperature=p.temperature,
        max_tokens=p.max_tokens,
        user_id=user.id,
        kind="prompt",
    )
    latency = int((time.monotonic() - start) * 1000)
    run = PromptRun(
        prompt_id=p.id, provider_id=provider.id, model=body.model or service._default_model(provider),
        input_variables=json.dumps(body.variables or {}), output=output,
        tokens_used=max(1, len(output.split()) // 2), latency_ms=latency,
        created_by=user.id,
    )
    db.add(run)
    db.commit()
    return {
        "output": output,
        "prompt_id": p.id,
        "provider_name": provider.name,
        "model": body.model or service._default_model(provider),
        "tokens_used": run.tokens_used,
        "latency_ms": latency,
    }


@router.get("/prompts/runs")
def prompt_runs(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    return [r.to_dict() for r in PromptRunRepository(db).recent(limit)]


# ---------------------------------------------------------------------------
# Model manager
# ---------------------------------------------------------------------------
@router.get("/embedding-models")
def list_embedding_models(db: Session = Depends(get_db),
                          user: User = Depends(require_permission("ai.models.read"))):
    return [m.to_dict() for m in EmbeddingModelRepository(db).list(limit=100)]


@router.post("/embedding-models")
def create_embedding_model(body: EmbeddingModelCreate, db: Session = Depends(get_db),
                           user: User = Depends(require_permission("ai.models.write"))):
    repo = EmbeddingModelRepository(db)
    if repo.get_by_key(body.model_key):
        raise ValidationError("Model key already exists")
    m = EmbeddingModel(name=body.name, model_key=body.model_key, kind=body.kind,
                       dimension=body.dimension, is_active=body.is_active)
    db.add(m)
    db.commit()
    return m.to_dict()


@router.patch("/embedding-models/{model_id}")
def update_embedding_model(model_id: int, body: EmbeddingModelUpdate, db: Session = Depends(get_db),
                           user: User = Depends(require_permission("ai.models.write"))):
    repo = EmbeddingModelRepository(db)
    m = repo.get_or_404(model_id)
    if body.name is not None:
        m.name = body.name
    if body.is_active is not None:
        m.is_active = body.is_active
    db.commit()
    return m.to_dict()


@router.delete("/embedding-models/{model_id}")
def delete_embedding_model(model_id: int, db: Session = Depends(get_db),
                           user: User = Depends(require_permission("ai.models.write"))):
    EmbeddingModelRepository(db).get_or_404(model_id)
    EmbeddingModelRepository(db).delete(model_id)
    return {"message": "Model deleted"}


# ---------------------------------------------------------------------------
# Inference logs
# ---------------------------------------------------------------------------
@router.get("/inference-logs")
def inference_logs(
    provider_id: Optional[int] = None,
    status: str = "",
    kind: str = "",
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("ai.logs.read")),
):
    logs = InferenceLogRepository(db).recent(limit, provider_id, status, kind)
    stats = {
        "by_status": InferenceLogRepository(db).count_by_status(),
        "total_tokens": InferenceLogRepository(db).total_tokens(),
    }
    return {"logs": [l.to_dict() for l in logs], "stats": stats}
