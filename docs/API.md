# API Guide

Base URL: `http://localhost:8000`; API prefix: `/api/v1`.

Health, registration, password login, OTP verification and refresh are public authentication steps. Operational endpoints require an `Authorization: Bearer <access_token>` header.

## Authentication and user administration

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | /api/v1/auth/register/start | Public | Start email-verified Viewer registration; admin@gmail.com is reserved |
| POST | /api/v1/auth/register/verify | Public | Verify registration OTP and activate the Viewer account |
| POST | /api/v1/auth/token | Public | Verify password and issue a login OTP challenge |
| POST | /api/v1/auth/login/verify | Public | Verify email OTP and issue JWT tokens |
| POST | /api/v1/auth/resend-code | Public | Resend an active email verification code |
| GET | /api/v1/auth/me | Authenticated | Current account |
| GET | /api/v1/auth/users | Admin | List users |
| POST | /api/v1/auth/users | Admin | Create an Analyst or Viewer account |
| PATCH | /api/v1/auth/users/{id} | Admin | Change role or enable/disable an account |
| DELETE | /api/v1/auth/users/{id} | Admin | Delete a non-admin account; audit history is retained |

Token requests use form fields `username` (email) and `password`. Access tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES`. Login requires a second email OTP factor; OTPs expire after 10 minutes, are single-use and allow at most five verification attempts. Configure SMTP environment variables for production email delivery.

Example:

```bash
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "username=admin@example.com" \
  --data-urlencode "password=YOUR_PASSWORD"
```

Create users as an administrator:

```json
{
  "email": "analyst@example.com",
  "password": "A-unique-password-with-12+chars",
  "role": "analyst"
}
```

Allowed roles: `admin`, `analyst`, `viewer`. Passwords require at least 12 characters. Public self-registration always creates a Viewer account after email OTP verification; admin@gmail.com is reserved and privilege elevation remains administrator-controlled. The first administrator is provisioned out of band with `python -m scripts.create_admin` using `ADMIN_EMAIL=admin@gmail.com`.

## Role permissions

- **Admin:** all capabilities, user administration, audit access and workflow decisions.
- **Analyst:** read operational data, create/update incidents, add knowledge articles and propose workflows.
- **Viewer:** read-only operational access.

## Operational endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /health | Service health |
| GET | /api/v1/dashboard/summary | Incident and pending workflow counters |
| GET | /api/v1/incidents | List incidents with filters and pagination |
| POST | /api/v1/incidents | Create incident (Admin/Analyst) |
| GET | /api/v1/incidents/{id} | Get incident |
| PATCH | /api/v1/incidents/{id} | Update incident (Admin/Analyst) |
| POST | /api/v1/intelligence/classify | Classify incident text |
| GET | /api/v1/incidents/{id}/related | Retrieve similar incidents |
| POST | /api/v1/intelligence/root-cause | Return evidence-ranked root-cause hypotheses |
| POST | /api/v1/logs/analyze | Analyze up to 500 log lines |
| GET | /api/v1/knowledge | List knowledge articles |
| POST | /api/v1/knowledge | Add article (Admin/Analyst) |
| GET | /api/v1/knowledge/search?q=... | Keyword search |
| GET | /api/v1/workflows | List workflow proposals |
| POST | /api/v1/workflows | Propose workflow (Admin/Analyst) |
| POST | /api/v1/workflows/{id}/approve | Record approval (Admin) |
| POST | /api/v1/workflows/{id}/reject | Record rejection (Admin) |
| GET | /api/v1/audit | List recent audit events (Admin) |

## Incident filters

`GET /api/v1/incidents?status=open&priority=critical&category=application&q=payment&limit=50&offset=0`

Statuses: `open`, `investigating`, `resolved`, `closed`. Priorities: `low`, `medium`, `high`, `critical`.

## Intelligence notes

- The classifier loads `backend/artifacts/incident_classifier.joblib` when present; otherwise it uses a transparent keyword fallback.
- Related-incident matching uses TF-IDF cosine similarity.
- Root-cause analysis aggregates rule-based log indicators and related incident categories. Evidence scores are not probabilities and must be validated by an engineer.
- Knowledge retrieval currently uses keyword matching; semantic vector retrieval is not yet implemented.

## Safety

Workflow approval/rejection records the decision only. No external remediation command is executed. Authentication uses JWT bearer tokens and Argon2 password hashes. Use HTTPS, a strong `SECRET_KEY`, rate limiting and operational security controls before public deployment.
