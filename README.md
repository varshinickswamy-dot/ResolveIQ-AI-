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

## Deploy the complete application on Vercel

The repository supports a single-project Vercel deployment: the Vite frontend is built from `frontend/`, while the FastAPI application is exposed through a Python Function at `api/index.py`. API requests use the same deployment origin (`/api/v1/...`), so `VITE_API_URL` can remain unset. Vercel does not provide persistent PostgreSQL storage for this application; connect a managed PostgreSQL database such as Neon or Supabase and use its pooled connection string.

### Vercel project settings

- Import the repository root (do not set `frontend/` as the Root Directory).
- Framework preset: Vite (or Other if Vercel does not detect the mixed project).
- Build command: `npm run build --prefix frontend`.
- Output directory: `frontend/dist`.
- Install command: `npm install --prefix frontend`.
- Keep the included `vercel.json` routing configuration.
- Add environment variables for Production: `APP_ENV=production`, `DATABASE_URL` (Neon pooled PostgreSQL URL), `SECRET_KEY` (unique random value at least 32 characters), `CORS_ORIGINS` (exact deployed Vercel origin), `ADMIN_USERNAME=admin`, `ADMIN_EMAIL=admin@gmail.com`, and a one-time `ADMIN_INITIAL_PASSWORD` (unique password of at least 16 characters).
- On the first production startup, the API automatically applies pending Alembic migrations under a PostgreSQL advisory lock and creates `admin@gmail.com` if it does not already exist. After the first successful deployment and admin creation, remove `ADMIN_INITIAL_PASSWORD` from Vercel environment variables; the stored administrator account remains.
- Configure SMTP for email-based two-step login and registration verification: `SMTP_HOST`, `SMTP_PORT` (usually `587`), `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, and `SMTP_USE_TLS=true`. Public registrations are email-verified and receive Viewer access. Admin access is never available through public registration.
- Leave `VITE_API_URL` unset for same-origin API requests. If you set a custom value, it must point to the same deployment API origin and must not include `/api/v1`.
- Set the Vercel Python runtime to Python 3.12 if prompted.

### Database initialization and first administrator

Production migrations are applied automatically by the FastAPI startup hook when the Vercel Python function starts. The hook uses a transaction-scoped PostgreSQL advisory lock so concurrent cold starts do not race the migration. Do not create tables manually in Neon SQL Editor. Keep all credentials in Vercel Environment Variables, never in Git. The initial administrator password is only used once to create the account; remove that variable after successful initialization.

### Deployment verification

After deploying, verify `https://your-project.vercel.app/health`, `https://your-project.vercel.app/docs`, and `https://your-project.vercel.app/api/v1/auth/me` (the last should return 401 when no bearer token is supplied). Then sign in with the administrator you created and test creating an incident. Review Vercel Function logs if any API route returns 500.

## Mobile preview and cloud deployment

You can monitor the repository and CI from an Android browser:

- GitHub repository: https://github.com/varshinickswamy-dot/ResolveIQ-AI-
- GitHub Actions: https://github.com/varshinickswamy-dot/ResolveIQ-AI-/actions

### Frontend preview on Vercel

1. Import this GitHub repository into Vercel.
2. Keep the repository root as the project root; the included `vercel.json` builds the `frontend` directory and publishes `frontend/dist`.
3. Add the environment variable `VITE_API_URL` with the deployed backend base URL (for example, `https://your-api.onrender.com`, without `/docs`).
4. Deploy and open the Vercel deployment URL on your phone.

### Backend deployment on Render

The included `render.yaml` describes the Docker-based API service. Before creating the service, provision a PostgreSQL database and supply its **internal** connection URL as `DATABASE_URL`. Set `CORS_ORIGINS` to the exact Vercel origin, such as `https://your-project.vercel.app`. Render generates a `SECRET_KEY` for the service. The Docker startup runs Alembic migrations before launching FastAPI.

After the first deployment, create the administrator from the Render Shell:

```bash
python -m scripts.create_admin --email admin@example.com
```

Enter a unique password when prompted. Do not commit credentials or share the generated secret.

**Deployment cost note:** Render PostgreSQL and service plans may incur charges. Review the selected plan and pricing before provisioning resources. The repository changes do not create cloud resources or incur charges by themselves.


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
