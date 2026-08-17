# Deployment Guide

## Option A — Local development (zero dependencies)

```bash
# Terminal 1 — backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-core.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Login: `admin@enterprise.com` / `Admin@12345`.

## Option B — Docker Compose (production-style stack)

```bash
# Full stack: frontend + backend + postgres + redis
docker compose up --build

# Optional services (profiles):
docker compose --profile storage up --build    # + MinIO object storage
docker compose --profile graphdb up --build    # + Neo4j graph DB
docker compose --profile searchdb up --build   # + Elasticsearch
```

| Service  | URL                 | Notes                        |
| -------- | ------------------- | ---------------------------- |
| Frontend | http://localhost    | NGINX serving SPA + API proxy |
| API      | http://localhost:8000 | Swagger at /api/docs        |
| Postgres | localhost:5432      | `ses` / `ses_secret`         |
| Redis    | localhost:6379      | broker + cache               |
| MinIO    | localhost:9001      | console (profile: storage)   |

## Option C — Cloud (Render / Vercel / any VM)

**Backend (Render, Railway, Fly.io, or any Docker host):**
1. Set env vars from `backend/.env.example` — **must change**: `SECRET_KEY`, `ENCRYPTION_KEY`, `ADMIN_PASSWORD`, `DATABASE_URL` (managed Postgres).
2. Deploy `backend/Dockerfile`.
3. Enable `USE_CELERY=true` + a `celery worker` process for background jobs.

**Frontend (Vercel / Netlify / NGINX):**
1. `cd frontend && npm run build`
2. Set `VITE_API_BASE=/api` (or the absolute API URL).
3. In Vercel, add a rewrite `{"source": "/api/(.*)", "destination": "https://<api-host>/api/$1"}`.

## Environment variables (backend)

| Variable                  | Default                 | Notes                                    |
| ------------------------- | ----------------------- | ---------------------------------------- |
| `SECRET_KEY`              | change-me…              | **REQUIRED in prod** — JWT signing       |
| `ENCRYPTION_KEY`          | (auto)                  | Fernet key for API-key encryption        |
| `DATABASE_URL`            | sqlite:///data/ses.db   | Postgres DSN in production               |
| `ALLOWED_ORIGINS`         | localhost:5173,3000     | CORS allow-list                          |
| `VECTOR_BACKEND`          | numpy                   | numpy \| faiss \| chroma                 |
| `EMBEDDING_MODEL`         | local                   | local \| provider \| BGE/E5 model id     |
| `EXTRACTION_BACKEND`      | rules                   | rules \| spacy \| llm                    |
| `REDIS_URL` / `CELERY_*`  | localhost:6379          | queues for async jobs                    |
| `USE_CELERY`              | false                   | true in production worker setups         |
| `USE_NEO4J` / `USE_ELASTICSEARCH` | false           | optional enterprise backends             |
| `SEED_DEMO_DATA`          | true                    | false in production                      |
| `ADMIN_EMAIL` / `ADMIN_PASSWORD` | admin@enterprise.com / Admin@12345 | first-run admin        |
| `MAX_UPLOAD_SIZE_MB`      | 50                      | upload limit                             |

## Health checks

- `GET /api/health` — service liveness + vector index size.
- `GET /api/admin/health/system` (admin) — env, python, backend details.
- Docker healthchecks: backend curls `/api/health`; frontend wgets `/`.

## Monitoring & logging

- All services log to stdout (collected by Docker).
- Inference logs, audit logs, and job progress are queryable in the UI (Admin → Logs, Model Manager → Inference log).
- Add Prometheus scraping by exposing `/metrics` if desired.

## Production checklist

- [ ] Rotate `SECRET_KEY`, set `ENCRYPTION_KEY`, change `ADMIN_PASSWORD`
- [ ] `ENVIRONMENT=production`, `DEBUG=false`
- [ ] `SEED_DEMO_DATA=false` (or reseed manually)
- [ ] Use managed PostgreSQL with TLS
- [ ] Terminate TLS at the load balancer / NGINX
- [ ] Add SSO/proxy auth if required by org policy
- [ ] Take nightly backups of the database + `data/` volume
- [ ] Pin image tags in CI and scan for CVEs
