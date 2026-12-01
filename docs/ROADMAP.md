# Implementation Roadmap

## Stage 1 — Foundation
- [x] Repository and project specification.
- [x] FastAPI application and health endpoint.
- [x] Incident lifecycle and dashboard counters.
- [x] Rule-based log analysis baseline.
- [x] Knowledge and workflow API foundations.
- [x] React dashboard starter and responsive styling.

## Stage 2 — MVP operations (implemented baseline)
- [x] Incident search, filters and pagination API.
- [x] Workflow proposal listing and approve/reject decisions.
- [x] Persistent audit-event records for incident and workflow changes.
- [x] Dashboard counts for active, critical, resolved and pending workflows.
- [x] Frontend workspaces for incidents, log analysis, knowledge and approvals.
- [x] CI checks for backend tests and frontend production build.
- [ ] Database migrations with Alembic.
- [ ] Authentication and role-based authorization.
- [ ] Browser-level tests and stronger integration test isolation.

## Stage 3 — AI intelligence
- [ ] Labelled incident dataset and baseline evaluation.
- [ ] Versioned incident classifier and SLA breach model.
- [ ] Duplicate/related incident retrieval.
- [ ] Document chunking, embeddings and pgvector.
- [ ] RAG with source citations and retrieval evaluation.
- [ ] LLM provider adapter and structured outputs.
- [ ] Evidence-ranked root-cause hypothesis evaluation.

## Stage 4 — Operations and deployment
- [ ] PostgreSQL and pgvector deployment.
- [ ] Redis/Celery asynchronous ingestion.
- [ ] OpenTelemetry instrumentation.
- [ ] Docker hardening and CI/CD.
- [ ] Cloud deployment, backups and monitoring.
- [ ] Security review, load testing and RBAC validation.

## Suggested 16-week schedule
Weeks 1–2 foundation; 3–4 incident workflows; 5–6 log and ML pipeline; 7–9 RAG and AI; 10–11 workflow approvals; 12–13 analytics; 14–15 hardening and deployment; 16 documentation and demonstration.
