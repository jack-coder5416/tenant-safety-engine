# Tenant Safety Engine

<div align="center">

**Enterprise-style AI safety operations, tenant isolation, and policy governance in one deployable workspace.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)](https://vite.dev/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2-D71F00)](https://www.sqlalchemy.org/)
[![Vercel](https://img.shields.io/badge/Vercel-Free%20Tier-000000?logo=vercel&logoColor=white)](https://vercel.com/)

</div>

## Why this project matters

AI products need more than a model call: they need tenant boundaries, repeatable policies, audit trails, API governance, and clear operational dashboards. **Tenant Safety Engine** combines these controls with a fast safety decision layer.

It is designed for:

- AI copilots and support assistants that serve multiple customers
- Enterprise moderation platforms
- Internal AI request gateways
- SaaS products requiring tenant-scoped API keys and policies
- Safety teams that need request history and explainable policy decisions

## Product highlights

| Capability | Real-world value |
|---|---|
| Multi-tenant workspaces | One platform can safely serve many customers |
| Username and API-key access | Supports human portal users and machine integrations |
| Tenant owner/member roles | Owners manage group users; members access the shared tenant context |
| Per-key safety policies | Different applications can enforce different rules |
| API-key lifecycle | Create, rotate, revoke, scope, and expire integration credentials |
| Monitoring and audit history | Track decisions, latency, risk, and every analyzed request |
| Super-admin management | Centrally manage all tenants, users, keys, and policies |
| System 1 safety decision layer | Laya-style category classification provides fast, routing-oriented decisions |

## High-level architecture

```mermaid
flowchart LR
    U[Browser or API client] --> V[Vite / React portal]
    V --> P[Vercel proxy / rewrites]
    P --> F[FastAPI application]
    F --> A[Admin authentication]
    F --> T[Tenant credential authentication]
    F --> K[API-key authentication]
    F --> I{Inference mode}
    I -->|Full local| L[Laya System 1 router]
    I -->|Full local| D[Detoxify toxicity model]
    I -->|Full local| R[Presidio PII detector]
    I -->|Vercel lite| H[Serverless-safe heuristic classifier]
    L --> E[Policy engine]
    D --> E
    R --> E
    H --> E
    E --> X[ALLOW / REVIEW / REDACT / BLOCK]
    X --> DB[(PostgreSQL on Vercel)]
    F --> DB
```

## System 1 decision model

The full local inference engine uses **Laya** as a fast System 1-style category router. Its role is rapid routing and category detection: a prompt is classified into policy categories, then the deterministic policy engine turns those categories into an operational decision.

The design separates:

1. **Fast model routing** — recognize likely safety categories
2. **Deterministic policy logic** — enforce block, review, redact, and allow rules
3. **Specialist signals** — toxicity and PII add supporting evidence
4. **Audit recording** — preserve request outcome, risk, policy version, and correlation ID

This makes the safety behavior easier to govern than relying on one opaque model response.

## Authentication and access model

```mermaid
flowchart TD
    Login[Login screen] --> Admin{Access type}
    Admin -->|Administrator| AB[Basic admin credentials]
    Admin -->|Tenant| TC{Tenant method}
    TC -->|Username/password| TU[Tenant user account]
    TC -->|API key| AK[Machine API key]
    AB --> SA[Super-admin portal]
    TU --> TO[Tenant owner or member]
    AK --> TI[Tenant API workspace]
    SA --> TM[Manage every tenant]
    TO --> US[Manage tenant users]
    TO --> TP[Use tenant monitoring]
    TI --> TP
```

- **Super admin:** platform-wide tenant and policy management
- **Tenant owner:** manages users and uses the tenant's shared API-key context
- **Tenant member:** uses the tenant portal and shared API-key context
- **API integration:** authenticates directly with `X-API-Key`

## Technology stack

| Area | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite, Ant Design, TanStack Query |
| API | FastAPI, Pydantic, Uvicorn |
| Database | SQLAlchemy 2, SQLite locally, PostgreSQL/asyncpg for deployment |
| Authentication | HTTP Basic credential checks and hashed tenant passwords |
| API security | Tenant-scoped API keys, SHA-256 key fingerprints, key expiry/revocation |
| Safety classification | Laya Router |
| Toxicity analysis | Detoxify |
| PII detection/anonymization | Microsoft Presidio |
| Deployment | Vercel frontend and Python serverless API |

## Core workflows

### Super-admin workflow

1. Sign in as the platform administrator.
2. Create or deactivate tenants.
3. Create API keys and optional tenant-owner credentials.
4. Add owners or members.
5. Configure block, review, redact, and allow categories per key.
6. Rotate or revoke keys.

### Tenant workflow

1. Sign in with tenant credentials or an API key.
2. View tenant-wide monitoring and request history.
3. Run prompts through the safety analyzer.
4. View the active policy assigned to the API-key context.
5. Owners can add tenant members.

### API workflow

```http
POST /api/v1/safety/analyze
X-API-Key: safety_your_key
Content-Type: application/json

{"prompt":"Review this content for safety"}
```

## Deployment model

### Local development

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install laya detoxify presidio-analyzer presidio-anonymizer
python -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Set `SAFETY_INFERENCE_MODE=lite` only for serverless testing. Full local inference uses `SAFETY_INFERENCE_MODE=full`.

### Vercel deployment

Vercel Free Tier is suitable for the React portal and lightweight API mode. The full Laya, Detoxify, Presidio, spaCy, and Transformer model stack is not a reliable fit for a free serverless function because of function size, cold-start time, memory, and execution limits.

The deployment configuration uses:

- `SAFETY_INFERENCE_MODE=lite` for fast serverless inference
- `POSTGRES_URL` or `POSTGRES_PRISMA_URL` for Vercel Postgres
- `DATABASE_URL` as a local SQLite fallback
- React output from `frontend/dist`
- FastAPI rewrites under `/api`

For production-grade full model inference, deploy the FastAPI worker to a container platform such as Railway, Render, Fly.io, Azure Container Apps, or AWS ECS and keep the Vercel frontend connected to that API.

## Vercel environment variables

```text
DATABASE_URL=sqlite is for local development only
POSTGRES_URL=from Vercel Postgres
POSTGRES_PRISMA_URL=optional Vercel integration value
ADMIN_USERNAME=your-admin-username
ADMIN_PASSWORD=your-secret-password
SAFETY_INFERENCE_MODE=lite
CORS_ORIGINS=["https://your-project.vercel.app"]
```

Use strong unique credentials. Never commit `.env` or production database URLs.

## Repository structure

```text
app/                 FastAPI application
api/index.py         Vercel Python entry point
classifiers/         Laya and toxicity integrations
pii/                 Presidio detection and anonymization
policy/              Policy evaluation
scoring/             Risk calculation
frontend/            React and TypeScript portal
migrations/          Database migrations
tests/               Backend integration tests
README.md            Project overview
vercel.json          Vercel build and routing configuration
requirements.txt     Serverless-safe API dependencies
```

## Run quality checks

```powershell
python -m pytest tests -q
cd frontend
npm test -- --run
npm run lint
npm run build
```

## Security notes

- Rotate all default and example credentials before production use.
- Store API keys in secrets managers; the portal shows raw keys only once.
- Use HTTPS and platform-managed secret variables.
- Add rate limiting, lockout policies, MFA, and audit log retention for a production rollout.
- Keep tenant and API-key authorization centralized and never infer tenancy from username alone.
