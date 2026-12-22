# Monorepo folder design

This document defines how the Secrets Manager + Parameter Store monorepo is organized. All product code lives in this single repository.

**Reference:** layout and cross-cutting patterns are aligned with [Prosbro](/home/gurjeet/projects/Prosbro) (`backend/`, `frontend/`, `infra/`, tenancy, Redis split, Next cookies + localStorage). SDKs and OpenAPI/Swagger are additions for this OSS product.

## Guiding rules

1. **`backend/`** — system of record API (+ workers/celery-style jobs).
2. **`frontend/`** — Next.js console app(s); BFF + cookies + localStorage like Prosbro.
3. **`sdks/`** — publishable clients (PyPI, npm, NuGet, …).
4. **`openapi/`** — Swagger/OpenAPI contract (backend-first delivery).
5. **`infra/`** — Postgres, Redis, compose, deploy env files (Prosbro-style).
6. **`docs/`** — architecture and human guides.
7. **Security boundary** — only backend touches Postgres decryption / plaintext secrets. Frontend never opens the DB.
8. **v1 tenancy** — single DB + `firm_id` in code (Prosbro `TenantOwnedModel` pattern).

## Target tree (Prosbro-aligned)

```text
secrets_manager/                      # repo root
├── LICENSE                           # MIT
├── CONTRIBUTING.md
├── SECURITY.md
├── README.md
├── .gitignore
├── .agents/rules/                    # agent rules (Prosbro-style)
├── .cursor/rules/                    # optional IDE rules
├── .github/
│   ├── workflows/                    # backend-*, ui-*, sdk-publish-*
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
├── backend/                          # API (FastAPI or Django — see project-plans)
│   ├── <project_package>/            # settings, urls/main, celery/worker, secrets_loader
│   ├── tenancy/                      # Firm model, middleware, firm-scoped queryset
│   ├── authentication/               # login/JWT or token auth APIs
│   ├── sm/                           # FastAPI project package (settings, main, deps)
│   │   ├── tenancy/                  # Firm model, firm_query helpers
│   │   ├── authentication/           # hashed API tokens + bootstrap
│   │   ├── secrets/                  # secret resources (sm.secrets — not stdlib)
│   │   ├── parameters/               # parameter store resources
│   │   ├── audit/
│   │   └── crypto/                   # envelope encryption + KmsProvider
│   ├── aws_compat/                   # narrow boto3 Secrets Manager door (later)
│   ├── alembic/
│   ├── scripts/
│   ├── tests/
│   ├── Dockerfile                    # optional / later
│   └── .env.example
├── frontend/
│   └── console/                      # Next.js admin (Prosbro contractor-ui analogue)
│       ├── app/
│       │   ├── auth/
│       │   ├── authentication/api/   # BFF route handlers
│       │   └── (app)/                # product routes
│       ├── lib/auth/                 # cookies, session, backend client
│       ├── store/                    # Axios + localStorage token/firmId
│       ├── Dockerfile
│       └── .env.example
├── cli/                              # Python CLI → native API (or under backend/scripts early)
├── sdks/
│   ├── python/                       # → PyPI
│   ├── typescript/                   # → npm (later)
│   ├── dotnet/                       # → NuGet (later)
│   └── …
├── openapi/
│   ├── openapi.yaml                  # from Swagger export
│   └── aws-compat.md
├── infra/
│   ├── docker-compose.yml            # local Postgres + Redis (apps may run on host)
│   ├── deployments/                  # prod-like compose + env files
│   └── scripts/
├── docs/
│   ├── architecture/
│   │   ├── folder-design.md          # this file
│   │   └── project-plans.md
│   ├── self-host/
│   └── sdk/
└── tools/
    ├── gen-sdk.sh
    └── lint.sh
```

## Path roles

| Path | Role |
|------|------|
| `backend/` | HTTP API, domain apps, crypto, Postgres, Redis, AWS compat, workers |
| `frontend/console/` | Next.js SSR + CSR; BFF; cookies + localStorage; API only |
| `cli/` | Operator CLI over native API |
| `sdks/<lang>` | Publishable clients (PyPI / npm / NuGet) |
| `openapi/` | Swagger contract for humans, SDKs, tests |
| `infra/` | Compose, Redis/Postgres, deploy envs |
| `docs/` | Architecture and guides |
| `SECURITY.md` / `CONTRIBUTING.md` | Vulnerability reporting + contribution rules |

## Backend internal layout (Prosbro-style domain apps)

Prefer **one Django/FastAPI “app” per domain** (like Prosbro `tenancy/`, `clients/`, …):

| App / package | Responsibility |
|---------------|----------------|
| `tenancy/` | Firm model, middleware, `firm_id` queryset helpers |
| `authentication/` | User/login/JWT and/or API tokens |
| `secrets/` | Secret + versions + stages |
| `parameters/` | Hierarchical parameters + SecureString |
| `crypto/` | Envelope encryption + `KmsProvider` |
| `aws_compat/` | Narrow boto3 Secrets Manager mapping |
| `audit/` | Who/what/when (no plaintext values) |
| Project package | Settings, URL/main mount, Celery/worker, secrets_loader, response utils |

Tenancy rule: every business row is firm-scoped; queries always filter `firm_id` (Prosbro `tenant_queryset` idea). v1 = single Postgres only.

## Frontend auth (copy Prosbro dual-store)

| Layer | Store | Use |
|-------|--------|-----|
| SSR / proxy gate | httpOnly cookies (`token`, `refresh`, `firmId`, …) | Route gating, BFF |
| CSR API calls | localStorage (`token`, `firmId`) | Axios `Authorization` + `X-Firm-Id` |
| Permissions / nav (optional) | Redis mirror | Server proxy reads; do not stash secrets permissions blindly in LS |

BFF: browser → Next `app/authentication/api/*` → backend `/api/...` → set cookies; client also persists LS for CSR.

## Language ownership

| Concern | Language | Location |
|---------|----------|----------|
| HTTP API, domain, crypto, AWS compat | Python | `backend/` |
| Console UI | TypeScript (Next.js) | `frontend/console/` |
| CLI | Python | `cli/` |
| Jobs | Python (Celery or worker) | inside `backend/` or sibling process |
| SDKs | Per language | `sdks/<name>` → PyPI / npm / NuGet |

## Data services (`infra/`)

| Service | Used by | Typical uses |
|---------|---------|--------------|
| Postgres | `backend/` | Source of truth; `firm_id` isolation |
| Redis | `backend/`, optionally Next proxy | Cache `/1`, broker `/0` (Prosbro split), rate limits, job queue |

`frontend/console` does not use `DATABASE_URL` for product data. Redis on the frontend is only for permission/session gate patterns if we mirror Prosbro — never for secret plaintext.

## Client doors into the API

```text
frontend/console  ──BFF + SSR/CSR──╗
cli               ─────────────────╣
sdks/*            ─────────────────╬──► backend  (Swagger / native API)
boto3             ──endpoint_url───╝      └── aws_compat/
```

## Delivery order

1. `infra` Postgres + Redis  
2. `backend` + Swagger — test all behavior via API  
3. `cli` + `sdks/python`  
4. `frontend/console`  
5. Package publish CI (PyPI, then npm, …)

## Root OSS files

- `LICENSE` (MIT)
- `CONTRIBUTING.md` — how to run backend tests, PR rules
- `SECURITY.md` — how to report vulns (no public exploit detail)
- `.github/` — PR/issue templates, CI
- `.agents/rules` / `.cursor/rules` — coding conventions (tenancy, no plaintext in logs)

## What not to do

- Do not put publishable SDK code inside `backend/`.
- Do not let frontend open Postgres or decrypt secrets locally.
- Do not skip `firm_id` filters “just for this query.”
- Do not start frontend until Swagger-covered API flows pass.

## Evolution checklist

| New thing | Put it in |
|-----------|-----------|
| API domain | `backend/<app>/` |
| UI | `frontend/console/` |
| Client library | `sdks/<lang>/` |
| API contract | `openapi/` + backend |
| Compose / env | `infra/` |
| Design note | `docs/architecture/` |
