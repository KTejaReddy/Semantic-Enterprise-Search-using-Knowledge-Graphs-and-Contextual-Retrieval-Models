# Release Notes

## v1.0.0 — Initial Release

**Semantic Enterprise Search using Knowledge Graphs and Contextual Retrieval
Models** — a complete enterprise knowledge intelligence platform.

### Highlights
- End-to-end document ingestion (PDF, DOCX, PPTX, XLSX, CSV, Markdown, TXT,
  EML, images with OCR) with automatic entity extraction, relationship
  detection, embedding generation, and vector indexing.
- **Hybrid Retrieval Engine** fusing three signals: keyword (BM25-style),
  dense vector (cosine), and knowledge-graph reasoning — with per-result
  explanations and confidence scores.
- **Interactive Knowledge Graph** explorer (React Flow) with zoom/pan,
  type-based styling, degree-scaled nodes, neighborhood expansion, shortest
  path discovery, centrality analysis, and community detection (NetworkX).
- **AI Assistant** with RAG: grounded, cited answers; extractive fallback when
  no LLM provider is configured (works fully offline).
- **Bring-Your-Own-Key AI Integrations**: OpenAI, Anthropic, Gemini, Groq,
  DeepSeek, OpenRouter, Mistral, Ollama, Azure OpenAI, and any
  OpenAI-compatible endpoint. Keys encrypted at rest (Fernet).
- **True RBAC** with four roles — Admin, Knowledge Manager, Research Analyst,
  AI Engineer — each with a distinct sidebar, dashboard, and permission set.
- **Prompt Studio**, **Model Manager**, **Knowledge Graph Lab**, **Analytics**,
  **Reports**, **Knowledge Timeline**, **Notifications**, **Audit Logs**,
  and a full **Admin Panel**.
- Enterprise engineering: repository/service layering, event bus, audit
  trail, rate limiting, input validation, Docker + Docker Compose + NGINX,
  GitHub Actions CI, and 12-factor env configuration.

### Demo Mode
- Runs out-of-the-box on SQLite + offline hashing embeddings — **zero external
  services required**. Swaps to PostgreSQL + FAISS + sentence-transformers via
  environment variables for production.

### Security
- PBKDF2-SHA256 password hashing, JWT access tokens
- Fernet-encrypted API keys; keys are never returned by the API
- Role-based endpoint protection + audit logging of every sensitive action

### Test Coverage
- 52 automated backend tests (auth, RBAC, documents, search, graph, AI, system)
- Strict TypeScript typecheck + production build on the frontend

### Known Limitations (v1)
- Advanced vector search requires installing `sentence-transformers`
  (`requirements-ai.txt`); the offline fallback is deterministic but less
  semantically rich.
- OCR requires an AI provider configured for image documents, or local tesseract.
- Background processing runs in-process; Celery workers are provided for
  production scale-out.
