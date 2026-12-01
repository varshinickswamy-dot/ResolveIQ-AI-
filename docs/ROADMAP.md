# Implementation Roadmap

## Stage 1 — Foundation
- [x] Repository and project specification.
- [ ] FastAPI application and health endpoint.
- [ ] Incident lifecycle and dashboard.
- [ ] Log analysis baseline.
- [ ] Knowledge and workflow foundations.
- [ ] React dashboard starter.

## Stage 2 — Reliable MVP
- Database migrations with Alembic.
- Authentication and role-based authorization.
- Pagination, filtering and structured errors.
- Incident creation and detail views.
- Bounded CSV/JSON log upload.
- Audit event persistence and workflow rejection.
- Integration and browser tests.

## Stage 3 — AI intelligence
- Labelled incident dataset and baseline evaluation.
- Versioned incident classifier.
- Duplicate/related incident retrieval.
- Document chunking, embeddings and pgvector.
- RAG with source citations and retrieval evaluation.
- LLM provider adapter and structured outputs.
- Root-cause hypothesis evaluation.

## Stage 4 — Operations and deployment
- PostgreSQL and pgvector.
- Redis/Celery asynchronous ingestion.
- OpenTelemetry instrumentation.
- Docker hardening and CI/CD.
- Cloud deployment, backups and monitoring.
- Security review and load testing.

## Suggested 16-week schedule
Weeks 1–2 foundation; 3–4 incident workflows; 5–6 log and ML pipeline; 7–9 RAG and AI; 10–11 workflow approvals; 12–13 analytics; 14–15 hardening and deployment; 16 documentation and demonstration.
