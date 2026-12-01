# API Guide

Base URL: `http://localhost:8000`; API prefix: `/api/v1`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Service health |
| GET | /api/v1/dashboard/summary | Incident and pending workflow counters |
| GET | /api/v1/incidents | List incidents with filters and pagination |
| POST | /api/v1/incidents | Create incident |
| GET | /api/v1/incidents/{id} | Get incident |
| PATCH | /api/v1/incidents/{id} | Update incident |
| POST | /api/v1/intelligence/classify | Classify incident text (trained model if available; transparent rules otherwise) |\n| POST | /api/v1/intelligence/root-cause | Return evidence-ranked root-cause hypotheses for an incident and log lines |\n| GET | /api/v1/incidents/{id}/related | Retrieve similar incidents using TF-IDF cosine similarity |\n| POST | /api/v1/logs/analyze | Analyze pasted log lines (maximum 500) |
| GET | /api/v1/knowledge | List knowledge articles |
| POST | /api/v1/knowledge | Add knowledge article |
| GET | /api/v1/knowledge/search?q=... | Keyword search |
| GET | /api/v1/workflows | List workflow proposals |
| POST | /api/v1/workflows | Propose workflow for an incident |
| POST | /api/v1/workflows/{id}/approve | Record human approval |
| POST | /api/v1/workflows/{id}/reject | Record human rejection |
| GET | /api/v1/audit | List recent audit events |

## Incident filters
`GET /api/v1/incidents?status=open&priority=critical&category=application&q=payment&limit=50&offset=0`

Supported statuses: `open`, `investigating`, `resolved`, `closed`. Priorities: `low`, `medium`, `high`, `critical`.

## Example: create incident
```json
{
  "title": "Payment API returning HTTP 503",
  "description": "Checkout requests intermittently fail",
  "category": "application",
  "priority": "high",
  "source": "manual"
}
```

## Example: approve workflow
```json
{ "reviewer": "Operations Analyst" }
```

Approval/rejection is recorded in the application database and audit trail. It does not execute a remediation action.

Interactive OpenAPI documentation is available at `/docs`. Authentication and production-grade authorization are not yet implemented.
