# Student Guide

Welcome! This guide gets you from **zero to searching semantically** in about
15 minutes. The platform is a Semantic Enterprise Search system: it reads your
organization's documents, builds a knowledge graph of who/what/how they connect,
and lets you ask questions in plain English.

---

## 1. Start the Platform

### Option A — Quick start (recommended)

```bash
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements-core.txt -r requirements-ai.txt
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**.

### Option B — Docker (single command)

```bash
docker compose up --build
```

Open **http://localhost:8080**.

## 2. Log In

Use a seeded account (see Trainer Guide), e.g.

```
admin@enterprise.com  /  Admin@12345
```

## 3. Tour of the Product

| Page | What you can do |
|---|---|
| **Dashboard** | KPIs, charts, recent documents, AI recommendations |
| **Documents** | Upload PDF/DOCX/PPTX/XLSX/CSV/MD/TXT/EML/images; watch them process |
| **Knowledge Graph** | Explore auto-extracted entities & relationships; find paths |
| **Semantic Search** | Keyword / vector / hybrid search with explanations & confidence |
| **AI Assistant** | Ask questions; get answers grounded in documents with citations |
| **Knowledge Timeline** | Browse documents by date |
| **Analytics** | Search trends, top documents, retrieval quality |
| **Reports** | Generate & export system reports |
| **AI Integrations** | (Admin) connect your own LLM API keys |
| **Prompt Studio** | (AI Engineer) author reusable prompt templates |
| **Admin** | (Admin) users, roles, audit logs, system settings |

## 4. Run a Semantic Search

1. Go to **Semantic Search**.
2. Type *"What projects involve artificial intelligence?"*
3. Press **Search**.
4. Read the **explanation** under each result — it shows which signals matched
   (keyword / vector / graph) and why the result is relevant.
5. Open a result to see **related documents** and **related entities**.

## 5. Explore the Knowledge Graph

1. Open **Knowledge Graph**.
2. Drag to pan, scroll to zoom.
3. Click an entity node → its connections highlight.
4. Use **Path Discovery**: e.g. from *"Sarah Chen"* to *"Project Atlas"* —
   the platform finds the shortest connecting path.
5. Check **Centrality** and **Communities** panels.

## 6. Ask the Assistant (RAG)

1. Open **AI Assistant**.
2. Without an AI provider, the assistant still demonstrates the retrieval
   pipeline using a local extractive fallback.
3. For full LLM answers, ask your instructor (or the admin) to connect a
   provider in **AI Integrations** with an API key. Answers then come with
   numbered citations linking back to the source documents.

## 7. Upload Your Own Documents

1. Open **Documents → Upload**.
2. Choose a file (try a `.txt` or `.md` first).
3. Watch it move through *uploaded → processing → ready*.
4. Search for content from *your* document — it is instantly searchable and
   its entities join the knowledge graph.

## 8. FAQ

**Why did my upload fail?** — Check the file is a supported type and under the
size limit; the error message appears in the Documents table.

**Why does the assistant answer without an API key?** — The built-in fallback
extracts answers from the top retrieved chunks so the demo works offline.

**Can I reset the data?** — Yes; see "Reset / Reseed" in the Trainer Guide.

## 9. Learning Resources

- `docs/ARCHITECTURE.md` — how the whole system fits together
- `docs/KNOWLEDGE_GRAPH.md` — extraction & analytics internals
- `docs/API.md` — every REST endpoint
- `docs/DEVELOPER.md` — extend & customize
