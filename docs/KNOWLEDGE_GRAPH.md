# Knowledge Graph Documentation

## What It Is

The platform automatically builds an **enterprise knowledge graph** from your
documents. Every document is parsed, entities are extracted, and relationships
between them are inferred — producing a connected map of your organization:

people → projects → departments → policies → technologies → locations

## Entity Types

| Type | Examples | Extraction cues |
|---|---|---|
| `person` | James Rodriguez, Sarah Chen | "X leads", "X worked on", "X authored", "by X" |
| `organization` | Acme Corp, Vertex AI | Title-case multi-word, known-org list |
| `department` | IT, Human Resources, Legal | "the X department", known-dept list |
| `project` | Project Atlas, Sentinel | "Project X", "X project/initiative/program" |
| `policy` | Cybersecurity Policy, Data Privacy Policy | "the X policy", "X policy" |
| `technology` | PostgreSQL, TypeScript, FAISS | known-tech list + title-case single words |
| `product` | Atlas AI, Copilot | "the X platform/tool" |
| `location` | Berlin, San Francisco | known-city list + geo list |
| `event` | annual summit, hackathon | "the annual X" |
| `concept` | Hybrid Retrieval, Knowledge Graphs | fallback title-case phrase |

## Relationship Types

| Type | Meaning | Example |
|---|---|---|
| `leads` | person → project/dept | James Rodriguez → Project Atlas |
| `works_on` | person → project | Sarah Chen → Atlas AI |
| `implements` | project → technology | Atlas AI → TypeScript |
| `part_of` | dept → org | Human Resources → Acme Corp |
| `authored_by` | document → person | Cybersecurity Policy → Dr. Elena Ruiz |
| `policy_of` | policy → dept | Data Privacy Policy → Legal |
| `located_in` | org/person → location | Acme Corp → Berlin |
| `mentions` | entity → entity (co-occurrence) | |
| `related_to` | semantic co-occurrence in a document | |

## Extraction Pipeline

1. **Text extraction** — PDF/DOCX/PPTX/XLSX/CSV/MD/TXT/EML/OCR (via provider).
2. **Chunking** — token-aware, ~800-token chunks with overlap.
3. **Entity detection** — hybrid approach:
   - Rule-based NER: curated gazetteers (organizations, departments, people,
     technologies, cities) + linguistic patterns (`Project X`, `X policy`,
     `X leads`, `X worked on`).
   - Optional: spaCy `en_core_web_sm` when installed.
   - Optional: LLM extraction via a configured AI provider.
4. **Normalization & dedupe** — case folding, alias merging, singular/plural
   collapse, "the " stripping.
5. **Relationship inference** — co-occurrence within a window of 3 sentences,
   plus pattern-based edges (`X leads Y`, `X works on Y`).
6. **Confidence scoring** — pattern hits score higher than co-occurrence.

## Graph Analytics (NetworkX)

The `graph_service` wraps NetworkX and exposes:

- **Centrality** — degree, betweenness, eigenvector, PageRank rankings
- **Community detection** — greedy modularity clustering
- **Shortest path** — BFS/`nx.shortest_path` between any two entities
- **Path discovery** — how two entities are connected (multi-hop paths)
- **Neighborhood expansion** — neighbors at depth 1–3 for the explorer
- **Graph metrics** — node/edge counts, density, connected components

## API Surface

| Endpoint | Purpose |
|---|---|
| `GET /api/v1/graph` | full graph for the explorer |
| `GET /api/v1/graph/stats` | node/edge counts + type distribution |
| `GET /api/v1/graph/entities` | entity list with filters |
| `GET /api/v1/graph/entities/{id}` | entity detail + neighbors |
| `GET /api/v1/graph/entities/{id}/neighbors` | depth-limited neighborhood |
| `POST /api/v1/graph/path` | shortest path between two entities |
| `GET /api/v1/graph/centrality` | centrality rankings |
| `GET /api/v1/graph/communities` | community detection |
| `POST /api/v1/graph/entities` | manual entity creation (Lab) |
| `POST /api/v1/graph/relationships` | manual edge creation (Lab) |
| `GET /api/v1/graph/lab/query` | natural-language Cypher-ish query |

## Interactive Explorer

The React frontend renders the graph with **React Flow**:

- **Zoom / pan / minimap** — full canvas navigation
- **Node coloring** — by entity type
- **Node sizing** — by degree (centrality)
- **Search & filter** — highlight by type or name
- **Click a node** — inspect properties + expand neighbors
- **Path discovery panel** — pick two entities, see the connecting path
- **Centrality panel** — top-ranked entities per metric
- **Communities panel** — clusters with per-community member lists

## Graph Reasoning in Retrieval

The graph powers the retrieval engine's third signal (see `docs/ARCHITECTURE.md`):

1. Extract query entities (`who`, `what`, org names).
2. Find matching nodes and their neighbors.
3. Boost documents linked to those entities.
4. Fuse the graph score into hybrid ranking.

Example: *"Who leads cybersecurity?"* → entity `Cybersecurity` (department) →
`leads` edge → `Dr. Elena Ruiz` → her documents rank first.
