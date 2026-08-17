# Trainer Guide

This guide is for **Trainers / Instructors / Lab Supervisors** who deploy the
platform for a class, workshop, or demonstration.

---

## 1. What the Platform Demonstrates

This is a complete Semantic Enterprise Search platform. It is ideal for
teaching and demonstrating:

1. **Information Retrieval** — keyword vs. vector vs. graph vs. hybrid retrieval.
2. **Knowledge Graphs** — automatic entity extraction, relationship inference,
   graph analytics (centrality, communities, shortest paths).
3. **RAG (Retrieval-Augmented Generation)** — grounding LLM answers in
   organizational documents with citations.
4. **Enterprise Architecture** — RBAC, BYOK AI providers, audit logging,
   repository/service/API layering, Docker deployment.
5. **Full-stack engineering** — FastAPI + React + TypeScript + modern tooling.

## 2. Demo Accounts (Seeded)

| Role | Email | Password |
|---|---|---|
| Admin | `admin@enterprise.com` | `Admin@12345` |
| Knowledge Manager | `knowledge.manager@enterprise.com` | `Demo@12345` |
| Research Analyst | `analyst@enterprise.com` | `Demo@12345` |
| AI Engineer | `ai.engineer@enterprise.com` | `Demo@12345` |

Demo data includes 14 enterprise documents (policies, project briefs, HR docs,
R&D notes, tech specs) with an auto-extracted knowledge graph of ~70 entities
and ~100 relationships.

## 3. Classroom Workflows

### Session 1 — Hybrid Retrieval (45 min)
1. Log in as the analyst.
2. Search *"cybersecurity policy"* in **keyword** mode → note exact-match hits.
3. Switch to **vector** mode → note semantically related but non-keyword hits.
4. Try **hybrid** mode → explain how the three signals are fused.
5. Ask the assistant *"Summarize the R&D department's projects"*.

### Session 2 — Knowledge Graphs (45 min)
1. Open the **Knowledge Graph** explorer.
2. Find the path between *"Sarah Chen"* and *"Project Atlas"*.
3. Show the centrality panel and explain why hub nodes rank high.
4. Upload a new document and watch the graph grow (entities → relationships).

### Session 3 — Roles & Security (30 min)
1. Log in as each role and compare sidebars/dashboards.
2. Show that the analyst cannot access Admin or AI Integrations.
3. In Admin → Audit Logs, show every action was recorded.

### Session 4 — Bring-Your-Own-Key AI (20 min)
1. As admin, open **AI Integrations → Providers**.
2. Add an OpenAI-compatible provider with a key (encrypted at rest).
3. Test the connection, then ask the assistant a question with citations.

## 4. Reset / Reseed the Demo

```bash
cd backend
taskkill //F //IM python.exe 2>/dev/null   # Windows: stop old servers
rm -f data/ses.db data/vectors/index.pkl data/encryption.key
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

The server auto-seeds on first boot (empty database). Fresh data = clean
demonstration every time.

## 5. Troubleshooting

| Symptom | Fix |
|---|---|
| Assistant says "no provider configured" | Add a provider in AI Integrations (admin) |
| Port 8000 already in use | `taskkill //F //PID <pid>` after `netstat -ano \| grep 8000` |
| Search feels keyword-only | Ensure documents have status `ready` and embeddings exist |
| Slow first boot | Embeddings use the offline hashing fallback — intentional for demos |
| Frontend can't reach API | Check Vite proxy (`frontend/vite.config.ts`) → port 8000 |

## 6. Grading / Evaluation Checklist

- [ ] Hybrid search returns relevant ranked results with explanations
- [ ] Knowledge graph auto-extracts entities & relationships from uploaded docs
- [ ] Path discovery and centrality work
- [ ] RBAC restricts features per role
- [ ] BYOK providers encrypt keys and power the assistant
- [ ] All tests pass (`pytest`)
- [ ] Docker deployment starts the full stack
