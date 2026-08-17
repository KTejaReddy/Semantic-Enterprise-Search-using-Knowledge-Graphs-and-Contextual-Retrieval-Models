# Developer Guide

## Prerequisites

- Python 3.12+
- Node.js 20+
- npm 10+

## 1. Backend setup

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements-core.txt      # everything needed to run
pip install -r requirements-ai.txt        # optional: torch + sentence-transformers + spaCy
python -m spacy download en_core_web_sm    # optional NER model

cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/api/docs

## 2. Frontend setup

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 — proxies /api → :8000
```

## 3. Running tests

```bash
cd backend
.venv\Scripts\python -m pytest tests/ -v
```

Tests use an isolated in-memory SQLite DB and the FastAPI TestClient. No external services required.

## 4. Project layout

```
backend/
├── app/
│   ├── core/           config, security, events, exceptions
│   ├── db/             session, init
│   ├── models/         SQLAlchemy models
│   ├── schemas/        Pydantic schemas
│   ├── repositories/   data access
│   ├── services/       business logic
│   ├── api/v1/         routes
│   ├── workers/        Celery app + tasks
│   ├── seed.py         roles, admin, demo corpus
│   └── main.py         FastAPI app
└── tests/              pytest suite
```

## 5. Adding a new API endpoint

1. Add a Pydantic schema in `app/schemas/`.
2. Add repository methods in `app/repositories/` if data access is needed.
3. Add a service method in `app/services/`.
4. Add the route in `app/api/v1/<module>.py`.
5. Mount the router in `app/api/router.py` if new.

## 6. Adding a new frontend page

1. Create `src/pages/MyPage.tsx`.
2. Add query hooks in `src/lib/queries.ts`.
3. Register the route in `src/App.tsx` (add a `RoleGuard` with allowed roles).
4. Add a nav item in `src/store/auth.ts` (`NAV_ITEMS`) with the roles that should see it.

## 7. Common tasks

**Re-seed the demo data (fresh knowledge graph):**
```bash
cd backend
rm -f data/ses.db data/vectors/index.pkl
uvicorn app.main:app --port 8000
```

**Rebuild embeddings with a new model:** set `EMBEDDING_MODEL` in `.env`, restart, then reprocess documents from the UI (Documents → ⟳) or via the Lab.

**Enable Celery workers (production):**
```bash
docker compose up -d redis
cd backend
export USE_CELERY=true
celery -A app.workers.celery_app worker --loglevel=info
```

## 8. Code style

- Backend: PEP 8, type hints on all public signatures, docstrings on services.
- Frontend: strict TypeScript; named exports; hooks for all data access.
- No placeholders or TODOs — every control must be wired to a real endpoint.
