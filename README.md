# ResolveIQ AI

**Enterprise AI-Powered Intelligent Operations, Root-Cause Analysis and Workflow Automation Platform**

ResolveIQ AI is an individual final-year engineering project combining incident management, operational log analysis, machine-learning triage, knowledge retrieval and human-approved workflow automation.

> **Status: Initial MVP foundation.** This repository contains a working API foundation and frontend starter. Production LLM, vector search, trained ML, live telemetry and cloud deployment are planned extensions, not completed features.

## Problem
Organizations receive operational incidents from applications, infrastructure, employees and customers. Manual triage slows response, hides recurring patterns and makes knowledge difficult to reuse.

## Proposed solution
- Incident creation, tracking, filtering and prioritization.
- Structured log analysis with explainable rule-based indicators.\n- TF-IDF incident category classifier training pipeline and related-incident similarity search.
- Knowledge article storage and keyword retrieval foundation.
- Workflow proposals with explicit human approval.
- Operational dashboard and API health visibility.
- Extension points for ML classification, RAG and root-cause analysis.

## Technology
- **Frontend:** React, TypeScript, Vite, responsive CSS.
- **Backend:** Python, FastAPI, Pydantic.
- **Persistence:** SQLAlchemy with SQLite locally; PostgreSQL planned.
- **AI roadmap:** scikit-learn, embeddings, pgvector and LLM provider adapter.
- **Operations:** Docker Compose, pytest and GitHub Actions.

## Quick start

### Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# Copy ../.env.example to .env in this backend directory
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173. The frontend expects the API at http://localhost:8000.

### Docker
```bash
docker compose up --build
```

## API
- `GET /health`
- `GET /api/v1/dashboard/summary`
- `GET|POST /api/v1/incidents`
- `GET|PATCH /api/v1/incidents/{id}`
- `POST /api/v1/intelligence/classify`\n- `GET /api/v1/incidents/{id}/related`\n- `POST /api/v1/intelligence/root-cause`\n- `POST /api/v1/logs/analyze`
- `GET|POST /api/v1/knowledge`
- `GET /api/v1/knowledge/search?q=...`
- `POST /api/v1/workflows`
- `POST /api/v1/workflows/{id}/approve`

## Root-cause investigation\n\nThe investigation endpoint combines rule-based log indicators with TF-IDF related-incident retrieval to rank candidate categories and show supporting line/incident references. Its scores are evidence counts, not probabilities; it produces hypotheses that require engineer validation.\n\n## Train the baseline classifier\n\nA small synthetic labelled dataset is included only to demonstrate the training pipeline. It is not representative of a real enterprise incident distribution.\n\n```bash\ncd backend\npython -m scripts.train_classifier --data data/incidents_sample.csv\n```\n\nThe generated model is saved under `backend/artifacts/`. The API uses transparent keyword classification until a trained model file is present. Evaluate with a larger, reviewed, organization-specific dataset before using predictions for operational decisions.\n\n## Documentation
- [Project specification](docs/PROJECT_SPECIFICATION.md)
- [Architecture](docs/ARCHITECTURE.md)
- [API guide](docs/API.md)
- [Implementation roadmap](docs/ROADMAP.md)

## Tests
```bash
cd backend && pytest -q
cd frontend && npm install && npm run build
```

## Safety and limitations
This is a development starter, not a production incident-response system. Do not connect it to real infrastructure or execute remediation commands. Workflow approval currently records a simulated approval only. Before handling real organizational data, implement authentication, authorization, migrations, rate limiting, secrets management, backups, security testing and production monitoring.
