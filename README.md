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
- Priority-based SLA exposure monitor with breach and at-risk indicators (demonstration targets; not a trained ML prediction).
- Knowledge article storage and keyword retrieval.
- Workflow proposals with recorded human approval or rejection.
- Audit-event records for incident and workflow changes.
- JWT authentication, rotating refresh sessions, login throttling and Admin / Analyst / Viewer role-based access.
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

## Recommended cloud deployment: Vercel frontend + Render API

ResolveIQ is a React frontend backed by FastAPI, SQLAlchemy and PostgreSQL. Deploy the frontend and API separately for a more reliable production setup: Vercel serves the static Vite build, while Render runs the persistent FastAPI service and connects to managed PostgreSQL. The Vercel Python Function route was removed because it can fail during serverless startup (database initialization, missing production environment settings, or function dependency/runtime issues) and surface the generic `FUNCTION_INVOCATION_FAILED` message shown in the signup screenshot.

### Vercel frontend

- Import the repository root (do not set `frontend/` as Root Directory).
- Framework: Vite.
- Install command: `npm install --prefix frontend`.
- Build command: `npm run build --prefix frontend`.
- Output directory: `frontend/dist`.
- Set `VITE_API_URL` to the public Render API URL, e.g. `https://resolveiq-ai-api.onrender.com` (no trailing slash and no `/api/v1` suffix).
- Redeploy after changing `VITE_API_URL`; Vite embeds it at build time.

### Render API + PostgreSQL

The included `render.yaml` provisions the Docker-based FastAPI API blueprint. Create/provision PostgreSQL and set the API's `DATABASE_URL` to the internal PostgreSQL connection string. Set `CORS_ORIGINS` to the exact Vercel production domain, such as `https://your-project.vercel.app`. Render generates `SECRET_KEY`; configure `APP_ENV=production`, `ADMIN_USERNAME=admin`, `ADMIN_EMAIL=admin@gmail.com`, and a one-time `ADMIN_INITIAL_PASSWORD` (at least 16 characters). Configure SMTP variables (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, `SMTP_USE_TLS=true`) to enable registration and login OTP email.

The Docker startup runs Alembic migrations before launching FastAPI. Create the initial administrator from the Render Shell:

```bash
python -m scripts.create_admin --email admin@example.com
```

Enter a unique password when prompted. Never commit credentials or share deployment secrets.

### Verify deployment

- Open `https://your-api.onrender.com/health`; expect JSON with `status: ok`.
- Open `https://your-api.onrender.com/docs` to verify FastAPI starts and exposes OpenAPI.
- Open the Vercel site and register. The API should return a clear 503 if SMTP is not configured, rather than a serverless invocation crash.
- If signup still fails, check Render service logs and confirm `DATABASE_URL`, SMTP settings and `CORS_ORIGINS`. Check Vercel's build logs for the correct `VITE_API_URL`.

**Cost note:** Render database/service tiers may incur charges. Review selected plans before provisioning. Repository changes alone do not create cloud resources or incur charges.

## Mobile preview and cloud deployment

- GitHub repository: https://github.com/varshinickswamy-dot/ResolveIQ-AI-
- GitHub Actions: https://github.com/varshinickswamy-dot/ResolveIQ-AI-/actions

## ResolveIQ visual identity

The frontend uses a project-specific Orchid / Aubergine design system: a deep plum command workspace for dark appearance and a porcelain-lavender surface system for light appearance. The appearance switch is available on the sign-in screen and in the authenticated workspace; the selected mode is retained in the browser. Responsive navigation becomes a horizontally scrollable touch rail on phones, while dense operational tables remain horizontally scrollable instead of crushing their columns.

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

Public registration is available to standard users with email OTP verification and the Viewer role. The reserved administrator account is `admin@gmail.com`; it cannot register through the public form and is provisioned on first production startup when `ADMIN_INITIAL_PASSWORD` is configured. Admin can sign in using username `admin` or `admin@gmail.com`, then complete email OTP verification. The administrator alone can provision, change roles, disable, and delete non-admin accounts and inspect the global audit log. All sign-ins require the password followed by a short-lived, single-use email verification code. SMTP configuration is required in production.

## API reference

Interactive OpenAPI documentation: http://localhost:8000/docs

- `GET /health`
- `POST /api/v1/auth/register/start` and `/register/verify` support email-verified Viewer registration. The reserved admin email cannot register publicly.
- `POST /api/v1/auth/token` (password step; issues an email challenge)
- `POST /api/v1/auth/login/verify` (second factor; returns tokens only after successful verification)
- `POST /api/v1/auth/resend-code`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/change-password` (authenticated; revokes refresh sessions)
- `GET|POST /api/v1/auth/users`, `PATCH /api/v1/auth/users/{id}`, and `DELETE /api/v1/auth/users/{id}` (Admin only)
- `GET /api/v1/dashboard/summary`
- `GET /api/v1/sla/overview`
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

Health, password login challenge, OTP verification and refresh endpoints are public by design. Email-verified Viewer registration is available. The reserved admin@gmail.com address cannot register publicly. All operational workspace routes require a valid bearer access token; user administration and audit records require the Admin role.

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

This is a development MVP, not a production incident-response system. Use HTTPS and a strong secret in deployment. Before handling real organizational data, complete password reset, move browser session handling to secure HttpOnly cookies where practical, strengthen audit retention controls, validate backups, add monitoring, perform independent security testing and review the deployment configuration. Login throttling, refresh-token rotation and email OTP verification are implemented, but do not replace a full security review.

Workflow approval currently records a decision only; it does not execute commands or modify external infrastructure. Root-cause output is evidence-ranked investigation guidance, not a verified diagnosis. The sample classifier data is synthetic.
