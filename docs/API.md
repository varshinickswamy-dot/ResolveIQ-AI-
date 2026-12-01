# API Guide

Base URL: `http://localhost:8000`; prefix: `/api/v1`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Service health |
| GET | /api/v1/dashboard/summary | Dashboard counters |
| GET | /api/v1/incidents | List incidents |
| POST | /api/v1/incidents | Create incident |
| GET | /api/v1/incidents/{id} | Get incident |
| PATCH | /api/v1/incidents/{id} | Update incident |
| POST | /api/v1/logs/analyze | Analyze pasted log lines |
| GET/POST | /api/v1/knowledge | List/create knowledge |
| GET | /api/v1/knowledge/search?q=... | Search knowledge |
| POST | /api/v1/workflows | Propose workflow |
| POST | /api/v1/workflows/{id}/approve | Record human approval |

Interactive OpenAPI documentation: `/docs`. Authentication and production authorization are not yet implemented in this foundation.
