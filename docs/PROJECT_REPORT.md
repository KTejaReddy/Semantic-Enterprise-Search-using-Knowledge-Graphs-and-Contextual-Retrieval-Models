# Project Report

## Semantic Enterprise Search using Knowledge Graphs and Contextual Retrieval Models

**B.Tech Final Year Project — Computer Science & Engineering**

---

## 1. Abstract

Enterprise organizations accumulate vast repositories of documents — policies,
project briefs, research notes, emails, and technical specifications. Traditional
search systems rely on lexical keyword matching and fail to capture the
semantic relationships between people, departments, projects, and knowledge.
This project presents an **Enterprise Knowledge Intelligence Platform** that
automatically ingests heterogeneous document formats, extracts entities and
relationships, constructs an organizational **Knowledge Graph**, generates
vector embeddings, and combines **graph-based reasoning with dense retrieval**
in a **hybrid retrieval engine** to deliver highly relevant, explainable search
results. The platform also provides a Retrieval-Augmented Generation (RAG)
assistant that answers natural-language questions with citations, plus full
enterprise features: role-based access control, bring-your-own-key AI
integrations, audit logging, analytics, and administration.

## 2. Problem Statement

Traditional enterprise search systems:

- rely primarily on keyword matching and fail to understand semantics;
- cannot connect documents to people, departments, projects, and policies;
- produce poor relevance, duplicate information, and slow knowledge discovery;
- fragment organizational knowledge and reduce employee productivity.

## 3. Proposed Solution

An end-to-end platform with five core capabilities:

1. **Ingestion** — parse PDF, DOCX, PPTX, XLSX, CSV, Markdown, TXT, EML, and
   images (OCR) into a unified document store with versioning and dedupe.
2. **Knowledge Graph Construction** — NLP-based entity extraction (people,
   organizations, departments, projects, policies, technologies, locations)
   and relationship inference, with normalization, deduplication, and
   confidence scoring.
3. **Embedding & Vector Indexing** — sentence embeddings (BGE/E5/miniLM family)
   per chunk, persisted in a cosine-similarity index (FAISS in production,
   numpy fallback for zero-config demos).
4. **Hybrid Retrieval** — fusion of keyword, dense vector, and knowledge-graph
   reasoning scores into a single ranked list with per-result explanations
   and confidence scores.
5. **Intelligence Layer** — RAG-based AI assistant with citations, graph
   analytics (centrality, communities, shortest paths), recommendations,
   clustering, analytics, and reporting.

## 4. System Architecture

Layered clean architecture:

```
┌─────────────────────────────────────────────┐
│  React SPA (Vite + TS + Tailwind + React Flow) │
└──────────────────────┬──────────────────────┘
                       │ REST / JSON (JWT)
┌──────────────────────▼──────────────────────┐
│  FastAPI — API layer (versioned routers)      │
│  Auth / RBAC middleware / validation / rate limit │
├──────────────────────────────────────────────┤
│  Service layer  (domain logic)                │
│  └─ Ingestion · Extraction · Graph · Search   │
│     Assistant · Analytics · Recommendations   │
├──────────────────────────────────────────────┤
│  Repository layer (SQLAlchemy data access)    │
├──────────────────────────────────────────────┤
│  Persistence: SQLite/PostgreSQL · Vector idx │
│  Event bus · Audit log · Celery workers       │
└──────────────────────────────────────────────┘
```

Patterns applied: **Provider Pattern** (AI providers), **Repository Pattern**
(data access), **Service Layer**, **Event Bus**, **Dependency Injection**,
**SOLID principles**, and **Plugin-style model registry**.

## 5. Hybrid Retrieval Algorithm

For a query *q*, each candidate document *d* receives:

```
score_hybrid(d) = w_k · norm(BM25(q,d))
                + w_v · norm(cosine(e_q, e_d))
                + w_g · norm(graph_reasoning(q,d))
```

- **Keyword signal** — token overlap weighted by inverse document frequency.
- **Vector signal** — cosine similarity between query and chunk embeddings.
- **Graph signal** — entities extracted from the query are matched to graph
  nodes; documents linked to those nodes (and their neighbors) are boosted.
- Weights are configurable via system settings; default `0.4 / 0.4 / 0.2`.

Each result includes a human-readable explanation of which signals matched,
making retrieval transparent and auditable.

## 6. Knowledge Graph Analytics

Implemented with NetworkX:

- **Degree / betweenness / eigenvector / PageRank centrality** — identifies key
  people, projects, and knowledge hubs.
- **Community detection** (greedy modularity) — discovers clusters such as
  "Cybersecurity team" or "R&D projects".
- **Shortest path discovery** — answers "how are these two entities related?"

## 7. RAG Assistant

1. Query → hybrid retrieval → top-k chunks.
2. Chunks + retrieved entities → prompt (system + user) → LLM (BYOK provider)
   or local extractive fallback.
3. Answer rendered with numbered **citations** linking to source documents,
   entity links, confidence, and latency.

## 8. Roles & Permissions

| Capability | Admin | Knowledge Manager | Research Analyst | AI Engineer |
|---|---|---|---|---|
| Dashboard & search | ✓ | ✓ | ✓ | ✓ |
| Upload / delete documents | ✓ | ✓ | ✗ | ✗ |
| Admin panel, users, audit | ✓ | ✗ | ✗ | ✗ |
| AI providers / keys | ✓ | ✗ | ✗ | ✓ (own tools) |
| Prompt Studio | ✓ | ✗ | ✗ | ✓ |
| Graph Lab | ✓ | ✓ | ✗ | ✓ |
| Reports | ✓ | ✓ | ✓ | ✗ |

## 9. Security

- JWT authentication; PBKDF2-SHA256 password hashing
- Fernet-encrypted API keys at rest — never exposed via API
- Rate limiting on auth endpoints; input validation everywhere (Pydantic)
- Audit log of all sensitive actions with IP/user-agent
- Role-based access control enforced server-side

## 10. Results & Evaluation

- **52 automated tests** pass across auth, RBAC, documents, search, graph, AI.
- Demo corpus: 14 documents → **~70 entities, ~100 relationships**, searchable
  end-to-end within seconds of seeding.
- Hybrid search ranks semantically relevant results above keyword-only matches
  and explains each ranking.
- Graph analytics completes in milliseconds on the demo corpus.

## 11. Future Work

- Fine-tuned embedding models per domain; LLM-powered entity resolution
- Active learning for extraction corrections
- Real-time streaming ingestion with Celery + Redis
- Multi-tenant isolation and SSO (OIDC/SAML)
- pgvector full-text + vector hybrid at database level
- Mobile clients and browser extension

## 12. Conclusion

The project delivers a production-grade Semantic Enterprise Search platform
that demonstrates how knowledge graphs and contextual retrieval models solve
real enterprise knowledge-discovery problems. It is immediately runnable,
fully documented, tested, and containerized — suitable for academic evaluation,
industrial showcases, and future production deployment.
