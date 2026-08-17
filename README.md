# Semantic Enterprise Search

**Enterprise-grade Semantic Search using Knowledge Graphs and Contextual Retrieval Models**

A production-ready Final Year B.Tech CSE project: ingest enterprise documents (PDF, DOCX, PPTX, XLSX, CSV, MD, TXT, email), automatically extract entities & relationships, build an organizational **Knowledge Graph**, generate vector embeddings, and combine **Keyword + Dense Vector + Graph Reasoning** (Hybrid Retrieval) to deliver explainable, highly relevant search results with an AI assistant.

---

## Quick start

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |  macOS/Linux: source .venv/bin/activate
pip install -r requirements-core.txt    # light, fully runnable
# Optional heavy AI: pip install -r requirements-ai.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

On first boot the platform seeds an admin user, 4 RBAC roles, and a realistic enterprise document corpus that flows through the real ingestion pipeline (extraction → graph → embeddings), so the knowledge graph and search are populated immediately.

### 2. Frontend (React + Vite + TS)

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 (proxies /api to :8000)
```

### 3. Login

| Role              | Email                             | Password     |
| ----------------- | --------------------------------- | ------------ |
| Administrator     | `admin@enterprise.com`            | `Admin@12345` |
| Knowledge Manager | `knowledge.manager@enterprise.com`| `Demo@12345`  |
| Research Analyst  | `analyst@enterprise.com`          | `Demo@12345`  |
| AI Engineer       | `ai.engineer@enterprise.com`      | `Demo@12345`  |

### 4. Full production stack (Docker)

```bash
docker compose up --build          # backend + frontend + postgres + redis + nginx
docker compose --profile storage up --build    # + MinIO
docker compose --profile graphdb up --build    # + Neo4j
docker compose --profile searchdb up --build   # + Elasticsearch
```

---

## Architecture

```
┌────────────────────────────┐        ┌──────────────────────────────┐
│  React + Vite + TS SPA    │  API   │  FastAPI backend             │
│  Role-based sidebar       │ ─────► │  Auth (JWT) · RBAC · Audit   │
│  Graph explorer (ReactFlow)│        │  Document pipeline           │
│  Semantic search · Charts │        │  Entity/Relation extraction  │
└────────────────────────────┘        │  Knowledge graph (NetworkX)  │
        NGINX (prod)                  │  Hybrid retrieval engine     │
                                      │  AI assistant (BYOK)         │
                                      │  Vector store (numpy/FAISS)  │
                                      └──────────┬───────────────────┘
                                                 │
                              ┌──────────────────┼──────────────────┐
                              ▼                  ▼                  ▼
                        PostgreSQL / SQLite   Redis / Celery   MinIO (docs)
```

**Design principles:** clean layered architecture (routes → services → repositories → models), module registry, event bus, workflow & rule engines, dependency injection, and full RBAC with per-role dashboards, sidebars, and actions.

**BYOK AI:** connect OpenAI, Claude, Gemini, Groq, DeepSeek, OpenRouter, Mistral, Ollama, Azure OpenAI, or any OpenAI-compatible endpoint with your own API keys — encrypted at rest with Fernet, never returned by the API.

---

## Documentation

| Guide | File |
| ----- | ---- |
| Architecture | `docs/ARCHITECTURE.md` |
| Developer Guide | `docs/DEVELOPER.md` |
| Deployment Guide | `docs/DEPLOYMENT.md` |
| API Reference | `docs/API.md` |
| Database Design | `docs/DATABASE.md` |
| Knowledge Graph | `docs/KNOWLEDGE_GRAPH.md` |
| Testing Guide | `docs/TESTING.md` |
| Trainer Guide | `docs/TRAINER_GUIDE.md` |
| Student Guide | `docs/STUDENT_GUIDE.md` |
| Release Notes | `docs/RELEASE_NOTES.md` |

---

## Tech stack

**Frontend:** React 18 · TypeScript · Vite · TailwindCSS · Framer Motion · React Router · TanStack Query/Table · Recharts · D3 · React Flow · Socket.IO

**Backend:** Python 3.12 · FastAPI · SQLAlchemy 2 · Pydantic v2 · PostgreSQL/SQLite · Redis · Celery · MinIO · NetworkX

**AI/Retrieval:** hybrid retrieval (BM25 + dense vectors + graph reasoning) · reciprocal-rank fusion · sentence-transformers / BGE / E5 (optional) · numpy/FAISS vector store · spaCy NER (optional) · BYOK LLM providers

**DevOps:** Docker · Docker Compose · NGINX · GitHub Actions · health checks · env-config · feature flags
