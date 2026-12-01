# Implementation Roadmap

## Stage 1 — Application foundation
- [x] FastAPI application and health endpoint.
- [x] Incident lifecycle and dashboard counters.
- [x] Rule-based log analysis baseline.
- [x] React dashboard starter and responsive styling.

## Stage 2 — MVP operations and intelligence
- [x] Incident filtering and pagination.
- [x] Workflow proposal and human decision recording.
- [x] Audit-event persistence.
- [x] Knowledge article storage and keyword search.
- [x] TF-IDF incident classifier training pipeline (synthetic demonstration data).
- [x] Related-incident similarity retrieval.
- [x] Evidence-ranked root-cause hypotheses.

## Stage 3 — Enterprise foundation
- [x] PostgreSQL driver and configuration.
- [x] Alembic schema migration baseline.
- [x] JWT bearer authentication.
- [x] Argon2 password hashing.
- [x] Admin, Analyst and Viewer role checks.
- [x] Administrator CLI bootstrap and admin-only user provisioning.
- [x] Frontend sign-in and role-aware controls.
- [x] Docker Compose PostgreSQL service and migration startup.
- [x] CI PostgreSQL migration and RBAC test job.
- [x] Refresh-token rotation and revocation endpoints (backend); frontend token renewal integration pending.
- [x] Persistent per-account and per-client failed-login throttling with a configurable lockout window.\n- [x] Authenticated password change with current-password verification and refresh-session revocation.\n- [ ] Password reset and recovery flow (requires verified email delivery).
- [ ] Production secrets management and deployment review.

## Stage 4 — AI intelligence\n- [x] Priority-based SLA exposure monitor with breach and at-risk calculations (transparent policy baseline, not ML).
- [ ] Evaluate classifier on a larger, reviewed, real-world labelled dataset.
- [ ] Incident severity and SLA breach prediction.
- [ ] Duplicate and related incident evaluation.
- [ ] Document chunking, embeddings and pgvector.
- [ ] RAG with source citations and retrieval evaluation.
- [ ] LLM provider adapter and structured outputs.
- [ ] Root-cause hypothesis evaluation against labelled historical incidents.

## Stage 5 — Operations and production hardening
- [ ] OpenTelemetry instrumentation.
- [ ] Redis/Celery asynchronous ingestion.
- [ ] Database backup and restore validation.
- [ ] Load testing and security review.
- [ ] CI/CD deployment, health checks and monitoring.
- [ ] End-to-end browser tests.
