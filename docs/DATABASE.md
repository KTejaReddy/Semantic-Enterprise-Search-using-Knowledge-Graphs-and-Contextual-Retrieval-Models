# Database Documentation

## Overview

The platform uses **SQLAlchemy 2.0 ORM** with a database-agnostic design:

| Environment | Engine | Vector Storage |
|---|---|---|
| Local demo (default) | SQLite (`ses.db`) | NumPy `.pkl` index on disk |
| Production (Docker) | PostgreSQL 16 | FAISS index (with optional pgvector) |

The schema is the same across environments — only the connection string and
vector backend change via environment variables.

---

## Entity Relationship Overview

```
┌─────────┐     ┌──────────────┐     ┌──────────────┐
│  User   │1───*│  Document    │1───*│  DocumentChunk│
└─────────┘     └──────────────┘     └──────────────┘
   │  │                │                      │
   │  │                │ 1                   │ 1
   │  │                ▼                      ▼
   │  │        ┌──────────────┐     ┌──────────────┐
   │  │        │  Topic       │     │   Embedding  │
   │  │        └──────────────┘     └──────────────┘
   │  │
   │  ├─────── AuditLog (many)
   │  ├─────── Notification (many)
   │  ├─────── Message (many) ─── Space (1)
   │  ├─────── ApiKeyProvider (many)
   │  ├─────── PromptTemplate (many)
   │  ├─────── SearchLog (many)
   │  └─────── UserSettings (1:1)

┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│  Entity      │1────*│ Relationship  │*────1│  Entity      │
│  (node)      │      │   (edge)      │      │  (node)      │
└──────────────┘      └──────────────┘      └──────────────┘
       │ 1                     │ 1
       │                       │
       *                       *
  DocumentEntity         DocumentRelationship
  (link table)           (link table)
```

---

## Tables

### `users`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| email | String(255) unique | Validated |
| full_name | String(255) | |
| hashed_password | String(255) | PBKDF2-SHA256, 200k iterations |
| role | String(20) | `admin` / `knowledge_manager` / `research_analyst` / `ai_engineer` |
| is_active | Boolean | |
| created_at / updated_at | DateTime | |

### `documents`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| title | String(512) | |
| description | Text | |
| category | String(100) | auto-classified |
| file_name | String(512) | |
| file_type | String(50) | pdf, docx, xlsx, pptx, csv, md, txt, eml, image |
| file_size | Integer | bytes |
| status | String(20) | uploaded → processing → ready / failed |
| checksum | String(64) | SHA-256, dedupe |
| version | Integer | increments on re-upload |
| word_count | Integer | |
| language | String(10) | |
| tags | JSON | |
| author_id | FK users | owner |
| source | String(50) | upload / seed / email |
| processing_error | Text | |
| created_at / updated_at | DateTime | |

### `document_chunks`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| document_id | FK | |
| chunk_index | Integer | |
| content | Text | |
| token_count | Integer | |

### `embeddings`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| document_id | FK | |
| chunk_id | FK nullable | |
| content | Text | original text |
| model | String(100) | e.g. `bge-base-en-v1.5` |
| vector | JSON / pgvector | 768-dim (BGE), 384-dim (miniLM), 768-dim (e5) |
| created_at | DateTime | |

### `entities` (knowledge graph nodes)
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| name | String(255) | normalized |
| type | String(50) | person, organization, department, project, policy, location, product, technology, event, concept |
| description | Text | |
| aliases | JSON | |
| properties | JSON | |
| confidence | Float | |
| source_docs | Integer | number of docs citing it |
| created_at / updated_at | DateTime | |

### `relationships` (knowledge graph edges)
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| source_id | FK entities | |
| target_id | FK entities | |
| relation_type | String(50) | works_on, leads, part_of, related_to, mentions, implements, authored_by, policy_of … |
| description | Text | |
| confidence | Float | |
| weight | Integer | edge weight for analytics |
| created_at | DateTime | |

### `api_key_providers`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| name | String(100) | |
| provider_type | String(50) | openai, anthropic, gemini, groq, deepseek, openrouter, mistral, ollama, azure_openai, openai_compatible |
| base_url | String(512) | |
| api_key_encrypted | Text | Fernet-encrypted (32-byte key from `ENCRYPTION_KEY`) |
| models | JSON | available model list |
| is_active | Boolean | |
| default_model | String(100) | |
| created_by | FK users | |
| created_at / updated_at | DateTime | |

### `prompt_templates`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| name | String(255) | |
| description | Text | |
| category | String(50) | question_answering, summarization, entity_extraction, analysis |
| system_prompt | Text | |
| template | Text | |
| variables | JSON | |
| is_active | Boolean | |
| version | Integer | |
| created_by | FK users | |
| created_at / updated_at | DateTime | |

### `audit_logs`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| user_id | FK nullable | |
| action | String(100) | e.g. `user.login`, `document.upload` |
| resource_type | String(50) | |
| resource_id | String(50) | |
| details | JSON | |
| ip_address | String(45) | |
| user_agent | String(255) | |
| created_at | DateTime | indexed |

### `notifications`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| user_id | FK | recipient |
| type | String(50) | document, system, approval, graph |
| title | String(255) | |
| message | Text | |
| is_read | Boolean | |
| created_at | DateTime | |

### `messages` / `spaces` (AI Assistant)
| Column | Type | Notes |
|---|---|---|
| spaces.id | Integer PK | chat session |
| spaces.name | String | |
| spaces.user_id | FK | |
| messages.id | Integer PK | |
| messages.space_id | FK spaces | |
| messages.role | String(10) | user / assistant |
| messages.content | Text | |
| messages.citations | JSON | RAG references |
| messages.created_at | DateTime | |

### `search_logs`
| Column | Type | Notes |
|---|---|---|
| id | Integer PK | |
| user_id | FK nullable | |
| query | String(512) | |
| mode | String(20) | hybrid / vector / keyword / graph |
| results_count | Integer | |
| latency_ms | Integer | |
| top_result | String(512) | |
| created_at | DateTime | |

### `user_settings`
| Column | Type | Notes |
|---|---|---|
| user_id | FK PK | |
| theme | String(20) | dark |
| language | String(10) | |
| notifications_enabled | Boolean | |
| default_search_mode | String(20) | |
| updated_at | DateTime | |

### `system_settings`
| Column | Type | Notes |
|---|---|---|
| key | String(100) PK | `embedding_model`, `retrieval.top_k`, `retrieval.weights`, `rag.citations` … |
| value | JSON | |
| updated_at | DateTime | |

### Link tables
- `document_entities` — document ↔ entity (many-to-many)
- `document_relationships` — document ↔ relationship (many-to-many)
- `document_topics` — document ↔ topic (many-to-many)

---

## Vector Storage

Two backends, selected automatically:

1. **NumPy fallback (default)** — embeddings serialized to
   `backend/data/vectors/index.pkl` as an `{id: ndarray}` map. Cosine similarity
   computed with vectorized matrix math. Persists across restarts.
2. **FAISS (production)** — set `VECTOR_STORE=faiss` to use a real FAISS
   `IndexFlatIP` persisted to disk.

Set `EMBEDDING_MODEL` to switch between `bge`, `miniLM`, or `e5` (all use the
hashing fallback when `sentence-transformers` is not installed, so the demo
works offline).

---

## Migrations

For production, enable Alembic:

```bash
cd backend
alembic init migrations
alembic revision --autogenerate -m "baseline"
alembic upgrade head
```

The app auto-creates tables on startup (`Base.metadata.create_all`) for the
demo, which is sufficient for a student deployment.

---

## Indexing & Performance

- Composite indexes on `documents(status, created_at)` and `documents(category)`.
- Indexed `entities(name)`, `relationships(source_id)`, `relationships(target_id)`,
  `audit_logs(created_at)`.
- Search logs and audit logs are append-only — archive them in production.

---

## Backup

SQLite demo:

```bash
sqlite3 backend/data/ses.db ".backup 'backup.db'"
```

PostgreSQL production:

```bash
docker exec <pg-container> pg_dump -U ses ses > backup.sql
```
