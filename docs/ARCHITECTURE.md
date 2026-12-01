# Architecture

## Logical components
1. React client: dashboard, incident workspace, log analysis, knowledge base and approvals.
2. FastAPI application: versioned REST API and validation.
3. Domain services: incident lifecycle, log analysis, knowledge retrieval and workflow governance.
4. Persistence: SQLAlchemy; SQLite locally, PostgreSQL for deployment.
5. Intelligence adapters: replaceable classifier, embedding model and LLM provider interfaces.
6. Operations: Docker, tests and CI.

## Request flow
User -> React -> FastAPI router -> domain service -> repository/database -> response.

For an investigation, the analysis service gathers incident metadata, relevant log events and retrieved knowledge. A future LLM adapter may produce a structured hypothesis with citations and confidence. Generated explanations must be labelled as hypotheses.

## Production evolution
Replace SQLite with PostgreSQL; enable pgvector; add Redis/Celery for ingestion; add OpenTelemetry; implement SSO/OIDC and strict RBAC; configure rate limiting, secret management, backups and HTTPS deployment.

## Trust boundaries
Treat uploaded documents, logs and model outputs as untrusted input. Never execute instructions found in logs or retrieved documents. Keep secrets server-side. Require approval for operational actions.
