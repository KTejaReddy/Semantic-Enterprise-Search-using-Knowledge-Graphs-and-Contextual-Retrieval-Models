# Architecture Guide

## 1. System Overview

Semantic Enterprise Search is a full-stack enterprise knowledge platform. It ingests documents, extracts entities and relationships, builds a knowledge graph, generates embeddings, and serves hybrid retrieval (keyword + vector + graph reasoning) with an AI assistant.

```
┌──────────────────────────────┐         ┌────────────────────────────────────────┐
│      React SPA (Vite)        │  HTTP   │            FastAPI Backend             │
│  Role-based UI & sidebars    │ ──────► │  Auth · RBAC · Audit · Rate limiting   │
│  React Flow graph explorer   │         │  Document pipeline (async)             │
│  Recharts analytics          │         │  Extraction → Graph → Embeddings      │
│  TanStack Query data layer   │         │  Hybrid retrieval engine               │
└──────────────────────────────┘         │  AI assistant (BYOK providers)         │
            │ NGINX (prod)               │  Prompt studio · Model manager         │
            ▼                            └───────────┬────────────────────────────┘
                                        SQLite/Postgres│ Redis/Celery │ MinIO
                                                       ▼              ▼        ▼
                                                 relational store   jobs/queue   objects
```

## 2. Backend Layered Architecture

Clean architecture with strict separation of concerns, top-down:

| Layer            | Path                        | Responsibility                                |
| ---------------- | --------------------------- | --------------------------------------------- |
| API (routes)     | `app/api/v1/*.py`           | HTTP contracts, auth guards, input validation |
| Services         | `app/services/*.py`         | Business logic, orchestration, pipelines      |
| Repositories     | `app/repositories/*.py`     | Data access; no business rules                |
| Models           | `app/models/*.py`           | SQLAlchemy ORM entities                       |
| Core             | `app/core/*.py`             | Config, security, events, exceptions          |

**Dependency rule:** routes depend on services; services depend on repositories; repositories depend on models. Nothing higher-level is imported into a lower layer.

## 3. Module Registry & Plugin Architecture

Each feature (documents, graph, search, AI, admin, lab…) registers itself through:

- **Routers** aggregated in `app/api/router.py`.
- **Services** as module singletons injected into routes via `Depends`.
- **Event handlers** registered on the in-process event bus (`app/core/events.py`).
- **Workflows** registered on the workflow engine (`app/services/workflow_service.py`).

New modules are added by creating a router + service + repository trio and including the router — no changes to existing modules required.

## 4. Event Bus

`EventBus.publish(name, payload)` fires handlers asynchronously (or `sync=True`). Built-in events:

- `document.processed` → creates user notifications
- `document.ingested` → knowledge timeline event

## 5. Workflow & Rule Engines

- **Workflow engine** chains named steps (e.g. `auto_ingest`, `llm_ingest`) exposed in the KG Lab.
- **Rule engine** evaluates boolean conditions against event context; used for approval-like automations.

## 6. Ingestion Pipeline

```
upload → save → enqueue (Celery or thread) → extract text → dedupe (hash)
→ chunk (1,200 chars, 200 overlap) → entity & relationship extraction
→ knowledge graph upsert → embeddings → vector index → topics → links
→ duplicate detection → timeline event → notification
```

Idempotent: reprocessing replaces chunks/vectors for that document and merges entities.

## 7. Retrieval Architecture

Three independent signals feed the **Hybrid Retrieval Engine**:

1. **Keyword** — BM25-flavored token overlap over chunk text (title boosted).
2. **Semantic** — cosine similarity over dense chunk embeddings.
3. **Graph** — query entities expanded through knowledge-graph neighbors; documents connected to matched entities are boosted.

**Fusion:** Reciprocal Rank Fusion (`score = Σ wᵢ / (k + rankᵢ)`, k=60) with per-signal weights; graph reasoning weighted highest. Every result carries `matched_by` + `score_breakdown` for explainability.

**Context expansion** rewrites the query with entity aliases and type hints before retrieval.

## 8. AI / BYOK Provider Layer

`AIProviderService` is the single gateway:

- Each provider (OpenAI, Claude, Gemini, Groq, DeepSeek, OpenRouter, Mistral, Ollama, Azure, compatible) maps to an OpenAI-compatible HTTP interface (Anthropic native for Claude; keyless for Ollama).
- API keys are encrypted at rest (Fernet) and masked in all responses.
- Chat, embeddings, and connection-test flows share one code path.
- Inference telemetry (tokens, latency, status, cost estimate) is persisted per call.

## 9. Embeddings

`EmbeddingService` resolves models in priority order:
1. Provider embedding model (BYOK, when configured)
2. sentence-transformers (BGE/E5, when installed)
3. Deterministic hashing embedder (trigram feature hashing + TF weighting) — always available offline.

Vectors are normalized to `VECTOR_DIMENSION`.

## 10. Vector Store

`VectorStore` abstraction with pluggable backends (`numpy` default, `faiss`, `chroma`):

- In-memory matrix persisted to `data/vectors/index.pkl`.
- Cosine search with optional document-level filtering.
- Thread-safe via a re-entrant lock.

## 11. Security Model

- **JWT** access + refresh tokens (HS256).
- **RBAC**: roles (admin, knowledge_manager, analyst, ai_engineer) own permission sets; every route uses `require_permission(...)` or `require_roles(...)`.
- **Encryption**: Fernet for API keys; key from `ENCRYPTION_KEY` or auto-generated keyfile (dev).
- **Audit logging**: every meaningful action recorded with actor, resource, IP, UA, status.
- **Rate limiting**: sliding-window per user+route.
- **Input validation**: Pydantic everywhere; strict file-size limits on uploads.

## 12. Frontend Architecture

```
src/
├── lib/          api client (axios+JWT refresh), types, TanStack Query hooks, utils
├── store/        Zustand auth store + role-based nav config
├── components/   ui (design system), layout (shell/sidebar/topbar), graph
├── pages/        one module per route
└── App.tsx       router + RequireAuth + RoleGuard
```

- **Role-based sidebars**: `navForRole()` filters NAV_ITEMS by the user's role.
- **Route guards**: `RoleGuard` redirects unauthorized roles.
- **Data layer**: every endpoint has a typed query/mutation hook; the axios interceptor transparently refreshes expired tokens.
