# ResolveIQ AI

**Enterprise incident intelligence, investigation and human-approved workflow platform.**

ResolveIQ AI is a final-year engineering project that combines incident management, operational log analysis, machine-learning triage, knowledge retrieval and controlled workflow approvals.

> **Project status:** Development MVP. PostgreSQL persistence, schema migrations, JWT login and role checks are implemented in this stage. Production-grade deployment and security validation remain future work.

## Current capabilities

- Incident creation, tracking, filtering and prioritization.
- Rule-based operational log analysis.
- TF-IDF incident category classifier training pipeline.
- Related-incident similarity search.
- Evidence-ranked root-cause investigation hypotheses.
- Knowledge article storage and keyword retrieval.
- Workflow proposals with recorded human approval or rejection.
- Audit-event records for incident and workflow changes.
- JWT authentication and Admin / Analyst / Viewer role-based access.
- PostgreSQL database support and Alembic schema migrations.
- Responsive React dashboard with a secure sign-in screen.

## Technology

- **Frontend:** React, TypeScript, Vite, responsive CSS.
- **Backend:** Python 3.12, FastAPI, Pydantic.
- **Persistence:** SQLAlchemy 2, PostgreSQL 16, SQLite for isolated tests.
- **Migrations:** Alembic.
- **Authentication:** JWT access tokens, Argon2 password hashing.
- **ML baseline:** scikit-learn TF-IDF and Logistic Regression.
- **Operations:** Docker Compose, pytest and GitHub Actions.

## Local setup

### 1. Configure environment

From the repository root:

```bash
cp .env.example .env
```

Set a strong, unique `POSTGRES_PASSWORD` and `SECRET_KEY` in `.env`. Generate URL-safe values with `openssl rand -hex 24` and `openssl rand -hex 32` respectively. The sample values are placeholders and must not be used for a public deployment. The backend reads both `backend/.env` and the repository-root `.env` for local runs.

### 2. Start PostgreSQL and the API

```bash
docker compose up --build -d db api
```

The API container waits for PostgreSQL, applies Alembic migrations, then starts FastAPI.

### 3. Create the first administrator

```bash
docker compose exec api python -m scripts.create_admin --email admin@example.com
```

Enter a strong password when prompted. The CLI does not print or store the plaintext password.

### 4. Start the frontend

```bash
docker compose up -d web
```

Open http://localhost:5173 and sign in with the administrator account you created.

### Local Python alternative

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m scripts.create_admin --email admin@example.com
uvicorn app.main:app --reload
```

For the Python alternative, ensure PostgreSQL is running and `DATABASE_URL` in the repository-root `.env` points to it. Run the frontend separately:

```bash
cd frontend
npm install
npm run dev
```

## Roles and permissions

| Capability | Admin | Analyst | Viewer |
|---|:---:|:---:|:---:|
| View incidents, dashboard, knowledge and workflows | Yes | Yes | Yes |
| Create and update incidents | Yes | Yes | No |
| Add knowledge articles | Yes | Yes | No |
| Propose workflows | Yes | Yes | No |
| Approve or reject workflows | Yes | No | No |
| Manage users and roles | Yes | No | No |
| View audit log | Yes | No | No |

New accounts are created by an administrator. Public self-registration is disabled.

## API reference

Interactive OpenAPI documentation: http://localhost:8000/docs

- `GET /health`
- `POST /api/v1/auth/token`
- `GET /api/v1/auth/me`
- `GET|POST /api/v1/auth/users` (Admin)
- `GET /api/v1/dashboard/summary`
- `GET|POST /api/v1/incidents`
- `GET|PATCH /api/v1/incidents/{id}`
- `POST /api/v1/intelligence/classify`
- `GET /api/v1/incidents/{id}/related`
- `POST /api/v1/intelligence/root-cause`
- `POST /api/v1/logs/analyze`
- `GET|POST /api/v1/knowledge`
- `GET /api/v1/knowledge/search?q=...`
- `GET|POST /api/v1/workflows`
- `POST /api/v1/workflows/{id}/approve` (Admin)
- `POST /api/v1/workflows/{id}/reject` (Admin)
- `GET /api/v1/audit` (Admin)

Except for health and token issuance, API routes require a valid bearer access token.

## Train the baseline classifier

A small synthetic labelled dataset is included to demonstrate the training pipeline. It is not representative of a real enterprise incident distribution.

```bash
cd backend
python -m scripts.train_classifier --data data/incidents_sample.csv
```

The generated model is saved under `backend/artifacts/`. The API uses transparent keyword classification until a trained model file is present. Evaluate with a larger, reviewed, organization-specific dataset before using predictions for operational decisions.

## Tests and CI

```bash
cd backend
python -m pytest -q
```

GitHub Actions validates PostgreSQL migrations, backend API/RBAC tests, classifier training and the frontend production build.

## Security and limitations

This is a development MVP, not a production incident-response system. Use HTTPS and a strong secret in deployment. Before handling real organizational data, add refresh-token rotation, rate limiting, account lockout, password reset, stronger audit retention controls, backups, monitoring, security testing and a reviewed deployment configuration.

Workflow approval currently records a decision only; it does not execute commands or modify external infrastructure. Root-cause output is evidence-ranked investigation guidance, not a verified diagnosis. The sample classifier data is synthetic.
