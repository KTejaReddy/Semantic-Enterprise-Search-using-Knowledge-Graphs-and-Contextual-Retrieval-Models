# API Documentation

Base URL: `/api` — interactive Swagger at `/api/docs`, ReDoc at `/api/redoc`.

**Auth:** `Authorization: Bearer <access_token>` on all endpoints except `/auth/*`.

## Authentication

| Method | Path                | Body                                              | Notes                      |
| ------ | ------------------- | ------------------------------------------------- | -------------------------- |
| POST   | `/auth/register`    | `{email, full_name, password, role_code, ...}`    | role_code: analyst (default) |
| POST   | `/auth/login`       | `{email, password}`                               | returns tokens + user      |
| POST   | `/auth/refresh`     | `{refresh_token}`                                 | rotates tokens             |
| POST   | `/auth/change-password` | `{current_password, new_password}`             |                            |
| GET    | `/auth/me`          | —                                                 | current user + role        |

## Documents

| Method | Path                            | Notes                                |
| ------ | ------------------------------- | ------------------------------------ |
| POST   | `/documents/upload`             | multipart file + category            |
| POST   | `/documents/create`             | `{title, content, category, ...}`    |
| GET    | `/documents`                    | paginated: q, category, doc_type, status, page |
| GET    | `/documents/filters`            | categories/types/statuses            |
| GET    | `/documents/{id}`               | full document (content included)     |
| PATCH  | `/documents/{id}`               | partial update                       |
| DELETE | `/documents/{id}`               | soft delete                          |
| POST   | `/documents/{id}/process`       | reprocess with `?method=rules|spacy|llm` |
| GET    | `/documents/{id}/chunks`        | chunks                               |
| GET    | `/documents/{id}/versions`      | version history                      |
| POST   | `/documents/{id}/versions`      | `{content, change_summary}`          |
| GET    | `/documents/{id}/links`         | related-document links               |
| POST   | `/documents/{id}/links`         | `{target_id, relation, strength}`    |
| GET    | `/documents/topics`             | topic clusters                       |
| GET    | `/documents/duplicates`         | duplicate groups                     |

## Knowledge Graph

| Method | Path                              | Notes                            |
| ------ | --------------------------------- | -------------------------------- |
| GET    | `/graph/query`                    | nodes+edges for the explorer     |
| GET    | `/graph/stats`                    | node/edge/type counts            |
| GET    | `/graph/entities`                 | list/search entities             |
| GET    | `/graph/entities/types`           | type distribution                |
| GET    | `/graph/entities/{id}`            | entity detail                    |
| POST   | `/graph/entities`                 | create                           |
| PATCH  | `/graph/entities/{id}`            | update                           |
| DELETE | `/graph/entities/{id}`            | delete                           |
| GET    | `/graph/entities/{id}/neighbors`  | local neighborhood (depth)       |
| GET    | `/graph/relationships`            | list relationships               |
| POST   | `/graph/relationships`            | create                           |
| DELETE | `/graph/relationships/{id}`       | delete                           |
| GET    | `/graph/centrality/{metric}`      | degree/betweenness/closeness/pagerank/eigenvector |
| GET    | `/graph/path`                     | shortest path `source_id`,`target_id` |
| GET    | `/graph/communities`              | louvain/label_propagation/greedy |
| GET    | `/graph/relationship-types`       | type counts                      |

## Search

| Method | Path              | Body/Query                                             |
| ------ | ----------------- | ------------------------------------------------------ |
| POST   | `/search`         | `{query, mode, filters, limit, offset, expand_context, explain}` |
| POST   | `/search/entities`| `{query, limit}`                                       |
| GET    | `/search/history` | `?limit=`                                               |
| GET    | `/search/suggest` | `?q=` → entity + document suggestions                   |

`mode`: `hybrid` (default) | `semantic` | `keyword` | `graph`. Response includes per-result `matched_by`, `score_breakdown`, `confidence`, `related_documents`, `related_entities`, plus `explanation`, `suggested_entities`, `expanded_query`.

## AI Assistant

| Method | Path               | Notes                                          |
| ------ | ------------------ | ---------------------------------------------- |
| POST   | `/assistant/ask`   | RAG Q&A: `{question, conversation[], mode, top_k, provider_id, model}` |
| POST   | `/assistant/summarize` | `{document_id, style: concise|detailed|bullet|executive}` |
| POST   | `/assistant/extract` | `{document_id, method}` → entities+relationships |

## AI Integrations

| Method | Path                       | Notes                                |
| ------ | -------------------------- | ------------------------------------ |
| GET    | `/ai/providers`            | active providers (masked keys)       |
| GET    | `/ai/providers/all`        | all providers                        |
| GET    | `/ai/providers/types`      | supported provider catalog           |
| POST   | `/ai/providers`            | create (api_key encrypted)           |
| PATCH  | `/ai/providers/{id}`       | update                               |
| DELETE | `/ai/providers/{id}`       | delete                               |
| POST   | `/ai/providers/test`       | connection test                      |
| POST   | `/ai/providers/{id}/toggle`| activate/deactivate                  |
| GET    | `/ai/prompts`              | prompt templates                     |
| POST   | `/ai/prompts`              | create template                      |
| PATCH  | `/ai/prompts/{id}`         | update                               |
| DELETE | `/ai/prompts/{id}`         | delete                               |
| POST   | `/ai/prompts/run`          | run template with variables          |
| GET    | `/ai/prompts/runs`         | run history                          |
| GET    | `/ai/embedding-models`     | model manager list                   |
| POST   | `/ai/embedding-models`     | register                             |
| PATCH  | `/ai/embedding-models/{id}`| update                               |
| DELETE | `/ai/embedding-models/{id}`| delete                               |
| GET    | `/ai/inference-logs`       | logs + token/status stats            |

## Analytics & Reports

| Method | Path                    | Notes                         |
| ------ | ----------------------- | ----------------------------- |
| GET    | `/analytics/dashboard`  | `?days=30` KPIs + charts      |
| GET    | `/analytics/reports`    | list                          |
| POST   | `/analytics/reports`    | generate snapshot             |
| GET    | `/analytics/reports/{id}` | detail                       |
| DELETE | `/analytics/reports/{id}` | delete                       |

## System

| Method | Path                                | Notes                    |
| ------ | ----------------------------------- | ------------------------ |
| GET    | `/system/notifications`             | list                     |
| GET    | `/system/notifications/unread-count`| count                    |
| POST   | `/system/notifications/mark-read`   | `{ids?, all?}`           |
| GET    | `/system/recommendations`           | personalized              |
| POST   | `/system/recommendations/{id}/dismiss` | dismiss               |
| GET    | `/system/timeline`                  | knowledge events          |
| GET    | `/system/settings`                  | grouped settings          |
| PUT    | `/system/settings`                  | bulk update               |
| POST   | `/system/settings/sync`             | restore defaults          |
| GET/POST | `/system/collaboration/spaces`    | spaces                    |
| GET/POST | `/system/collaboration/spaces/{id}/messages` | messages      |

## Admin

| Method | Path                  | Notes                        |
| ------ | --------------------- | ---------------------------- |
| GET    | `/admin/stats`        | platform KPIs                |
| GET    | `/admin/audit-logs`   | audit trail                  |
| GET    | `/admin/jobs`         | job queue                    |
| GET    | `/admin/jobs/{id}`    | job detail                   |
| GET    | `/admin/health/system`| health                       |

## Users & Roles

| Method | Path                 | Notes                          |
| ------ | -------------------- | ------------------------------ |
| GET    | `/users`             | admin                          |
| POST   | `/users`             | create                         |
| PATCH  | `/users/{id}`        | update (incl. role)            |
| DELETE | `/users/{id}`        | deactivate                     |
| GET    | `/users/roles`       | roles + permission sets        |
| GET    | `/users/permissions` | permission catalog             |
| POST   | `/users/roles`       | create custom role             |
| PATCH  | `/users/roles/{id}`  | update custom role             |

## Lab

| Method | Path                     | Notes                          |
| ------ | ------------------------ | ------------------------------ |
| GET    | `/lab/workflows`         | workflow engine                |
| POST   | `/lab/workflows/{name}/run` | execute workflow             |
| GET    | `/lab/rules`             | rule engine                    |
| POST   | `/lab/rules/evaluate`    | evaluate rules                 |
| POST   | `/lab/train`             | retrain document extraction    |
| POST   | `/lab/evaluate`          | retrieval evaluation           |
| POST   | `/lab/experiments`       | graph experiments              |

## Error format

```json
{
  "detail": "Human readable message",
  "code": "permission_denied | not_found | validation_error | ...",
  "details": {}
}
```

HTTP statuses: 400 (bad request), 401 (unauth), 403 (forbidden), 404 (not found), 409 (conflict), 422 (validation), 429 (rate limit), 502 (provider error).
