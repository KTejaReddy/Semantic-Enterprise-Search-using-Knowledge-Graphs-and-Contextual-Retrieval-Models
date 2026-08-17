# Testing Documentation

## Overview

The backend ships with an automated **pytest** suite covering authentication,
RBAC, document ingestion, semantic search, knowledge graph, AI providers, and
system administration. The frontend is covered by TypeScript strict type
checking plus a production build.

**Current status: 52 tests passing.**

## Backend Tests

### Running the suite

```bash
cd backend
.venv/Scripts/python -m pytest tests/ -v
```

### Test configuration (`tests/conftest.py`)

- Uses an isolated SQLite database in a temp directory.
- Disables seed-on-startup for deterministic tests.
- Provides fixtures:
  - `client` — TestClient with fresh DB
  - `admin_token`, `manager_token`, `analyst_token`, `engineer_token` —
    authenticated session per role
  - `sample_document` — an uploaded, processed document

### Test files

| File | Coverage |
|---|---|
| `test_auth.py` | register, login, me, wrong password, duplicate email, token validity |
| `test_rbac.py` | role matrix — what each role may/may not access (admin-only endpoints, analyst restrictions, etc.) |
| `test_documents.py` | upload (txt), listing, detail, delete, RBAC on upload/delete, document lifecycle |
| `test_search.py` | hybrid/vector/keyword/graph search modes, result shape, empty queries, RBAC |
| `test_graph.py` | graph retrieval, entity detail, neighbors, shortest path, centrality, communities |
| `test_ai.py` | provider CRUD, encryption at rest (key never returned), test-connection error handling, prompts CRUD, admin-only access |
| `test_system.py` | notifications, audit logs, system settings, analytics, reports, health |

## Frontend Checks

```bash
cd frontend
npx tsc -b          # strict TypeScript check
npm run build       # production build (also typechecks)
npm run lint        # ESLint, if configured
```

## Manual QA Checklist

### Authentication & RBAC
- [ ] Register a new user → auto-login
- [ ] Wrong password rejected
- [ ] Each role sees only its own sidebar items & dashboard
- [ ] Direct URL access to forbidden pages redirects to home

### Documents
- [ ] Upload each supported type (txt, md, csv, pdf, docx, xlsx, pptx, eml)
- [ ] Status transitions uploaded → processing → ready
- [ ] Re-uploading an identical file reports duplicate
- [ ] Delete removes document and its chunks/embeddings

### Knowledge Graph
- [ ] Graph explorer renders nodes/edges with type colors
- [ ] Clicking a node shows properties + neighbors
- [ ] Path discovery returns a valid path or empty result
- [ ] Centrality & communities panels populate

### Search
- [ ] Hybrid search returns ranked results with explanations
- [ ] Each mode (keyword/vector/graph/hybrid) behaves distinctly
- [ ] Confidence scores present
- [ ] Related documents & entities shown

### AI Integrations
- [ ] Admin can add/update/delete providers
- [ ] API keys are masked and never returned by the API
- [ ] Test Connection validates the endpoint
- [ ] Assistant produces cited answers with a provider; falls back without one

### Admin
- [ ] User creation, role change, deactivation
- [ ] Audit log entries appear after actions
- [ ] System settings persist

## Continuous Integration

`.github/workflows/ci.yml` runs on push/PR:

1. Backend: install core deps → `pytest`
2. Frontend: `npm ci` → `tsc -b` → `npm run build`

## Performance Smoke Test

- Hybrid search over the demo corpus: **< 300 ms**
- Graph analytics on ~100 nodes: **< 50 ms**
- Document processing (text): **< 1 s**
