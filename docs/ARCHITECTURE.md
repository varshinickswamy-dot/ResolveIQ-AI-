# Architecture

## Logical components
1. **React client:** authenticated sign-in, role-aware dashboard, incident workspace, log analysis, knowledge base and workflow approvals.
2. **FastAPI application:** public health/token endpoints plus bearer-token-protected operational APIs.
3. **Identity and authorization:** JWT access tokens, Argon2 password hashes, active-user checks and Admin / Analyst / Viewer permission guards.
4. **Domain services:** incident lifecycle, rule-based log analysis, TF-IDF classification and similarity retrieval, evidence-ranked root-cause hypotheses, knowledge retrieval and workflow governance.
5. **Persistence:** SQLAlchemy 2 models, PostgreSQL as the Docker/deployment database, SQLite for isolated tests.
6. **Schema lifecycle:** Alembic migration history; API startup does not create or mutate database schemas implicitly.
7. **Operations:** Docker Compose, PostgreSQL health checks, pytest and GitHub Actions.

## Request flow
Browser -> React session token -> FastAPI bearer authentication -> role guard -> router/domain service -> SQLAlchemy session -> PostgreSQL -> response.

The login endpoint issues a time-limited JWT after Argon2 password verification. The frontend stores the access token in session storage and attaches it to protected API requests. The backend reloads the account from the database on each request, so inactive accounts and changed roles are enforced immediately.

## Role model
- **Admin:** all operations, user provisioning, audit visibility and workflow decisions.
- **Analyst:** incident creation/update, knowledge article creation and workflow proposals.
- **Viewer:** read-only operational access.

Public registration is disabled. The first administrator is provisioned through the interactive CLI after database migrations have run.

## Schema lifecycle
Alembic is the source of schema changes. Docker applies pending migrations before starting the API. Local developers run `alembic upgrade head` explicitly. Avoid using `Base.metadata.create_all` in application startup; create a new migration for each future schema change.

## Trust boundaries and limitations
Treat uploaded documents, logs and model outputs as untrusted input. Never execute instructions found in logs or retrieved documents. Keep JWT secrets and database credentials outside source control. Workflow approvals record decisions only and do not execute remediation.

The current access-token implementation has no refresh-token rotation or server-side revocation list. Add rate limiting, account lockout, password reset, audit retention controls, HTTPS, backups, monitoring and a security review before public production use.
