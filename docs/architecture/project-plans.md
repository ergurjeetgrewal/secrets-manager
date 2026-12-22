# Detailed plan per monorepo project

Companion to [folder-design.md](./folder-design.md). This file is the working plan for **each** top-level project in the monorepo: purpose, scope, tech, phases, and boundaries.

**Product:** open-source Secrets Manager + Parameter Store, self-hostable and hosted. Users of the hosted deployment need a token + SDK/`base_url`. Encryption: operator-held per-firm KEKs (envelope encryption). Tenancy: shared Postgres + `firm_id` by default; flag for dedicated DB per firm. boto3: narrow Secrets Manager subset only in v1.

---

## Locked from product discussion

| Topic | Decision |
|-------|----------|
| License | **MIT** — `LICENSE` at repo root |
| Community / security files | `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md` (optional), `.github` templates, agent/cursor **rules** (Prosbro-style `.agents/rules` / `.cursor/rules`) |
| Package publish | PyPI (Python SDK + maybe CLI), npm (TS SDK later), NuGet (.NET later) — each under `sdks/<lang>` with CI publish |
| Web auth | **httpOnly cookies (SSR/proxy)** + **localStorage (CSR/Axios)** — same dual pattern as Prosbro |
| Tenancy v1 | **Single Postgres** + `firm_id` enforced in code (dedicated DB mode later only) |
| Delivery order | **Backend + Swagger/OpenAPI first**; exercise everything via API; **frontend after** API is solid |
| Reference codebase | Mirror patterns from `/home/gurjeet/projects/Prosbro` (layout, tenancy, Redis split, Next BFF auth) |

## Still open (need from you)

| Topic | Why |
|-------|-----|
| **Public product / PyPI package name** | e.g. `secrets-manager`, `firmsecrets`, brand name — drives package paths and README |
| **Backend framework** | Prosbro is **Django + DRF**; we earlier said **FastAPI**. Copying Prosbro folders is easy either way — but domain app layout vs FastAPI routers differs. Pick one. |
| **API response shape** | Prosbro uses `{ status, message, data }`. Swagger-first REST often uses raw resources + HTTP codes. Prefer Prosbro envelope for familiarity, or classic OpenAPI resources? |
| **Git remote / org** | Where repos and package namespaces live (GitHub org name for CI + PyPI ownership) |

Dedicated multi-DB flag stays designed but **out of v1 build**.

---

## Project map

```text
apps/api          → system of record
apps/web          → Next.js console (SSR → API)
apps/cli          → operator CLI
apps/worker       → async jobs (rotation, etc.)
sdks/*            → publishable clients
openapi/          → API contract
deploy/           → run the stack
docs/             → humans
tools/            → codegen / lint
```

Dependency direction (allowed):

```text
sdks → openapi (generate/consume)
apps/cli → native API (HTTP)
apps/web → native API (HTTP)
apps/worker → api domain libs OR internal HTTP / Redis jobs owned by api
apps/api → Postgres, Redis, KmsProvider
deploy → builds apps/*
```

Forbidden: `apps/web` → Postgres; `sdks/*` → `apps/api` source imports; `apps/cli` → DB.

---

## 1. `apps/api` — FastAPI backend

### Purpose

Single system of record for firms, projects, environments, tokens, secrets, parameters, audit, and crypto. Exposes:

1. **Native OpenAPI HTTP API** (CLI, SDKs, Next.js).
2. **Narrow AWS Secrets Manager compatible** endpoint for boto3 (`endpoint_url`).

### Tech

- Python 3.12+, FastAPI, uvicorn
- SQLAlchemy / SQLModel + Alembic
- Postgres (async driver), Redis
- Pydantic settings (12-factor env)
- Cryptography (AES-256-GCM) + `KmsProvider` protocol

### Internal packages

| Package | Plan |
|---------|------|
| `core/` | Settings, logging, auth deps, error model, middleware |
| `domain/` | Firm, Project, Env, Token, Secret, Parameter services — no FastAPI |
| `db/` | Models, repositories, `TenantContext`, shared vs dedicated resolver |
| `crypto/` | Envelope encrypt/decrypt; LocalKms / later AWS KMS / Vault |
| `api/` | Native routers: health, firms, projects, envs, tokens, secrets, params, audit |
| `aws_compat/` | SigV4 verify (or documented static key mapping), action dispatch to domain |
| `workers/` | Enqueue helpers for rotation jobs |

### Data & tenancy

- Hierarchy: **Firm → Project → Environment → resources**
- Default `TENANCY_DB_MODE=shared`: every row has `firm_id`
- `TENANCY_DB_MODE=dedicated`: resolver maps `firm_id` → DSN; identical schema per firm DB; control-plane registry for firm metadata + DSNs
- Redis: rate limits, optional metadata cache (never long-cache plaintext), job queue keys

### Encryption plan

- Secrets: always envelope (DEK per version, wrapped by per-firm KEK)
- Parameters: encrypt only `SECURE_STRING`
- Metadata (names, paths, tags, stages) plaintext
- Hosted: you manage per-firm KEKs via `KmsProvider`

### Auth plan

- API tokens: create once, store hash, scopes (secrets R/W, params R/W, admin), optional project/env bind
- Bootstrap admin token via env/CLI on first start (self-host)
- Hosted: signup/provision firm → issue token

### Native API (v1 surface)

- Secrets: create, get value, put value, list, delete, describe, stage labels (`CURRENT` / `PENDING` / `PREVIOUS`)
- Parameters: put, get (`with_decryption`), delete, list by path; types `STRING`, `STRING_LIST`, `SECURE_STRING`
- Admin: firms, projects, envs, tokens, audit list

### boto3 narrow (v1)

Support approximately: `CreateSecret`, `GetSecretValue`, `PutSecretValue`, `DescribeSecret`, `ListSecrets`, `DeleteSecret`. Document credential mapping. No SSM AWS API in v1.

### Phases

1. Health + settings + Postgres/Redis wiring + empty OpenAPI
2. Firms/projects/envs + tokens
3. Secrets envelope CRUD + stages
4. Parameters + SecureString
5. Audit + rate limits
6. aws_compat narrow
7. Dedicated DB mode
8. Rotation hooks → Redis → `apps/worker`

### Done means

- Compose can run API against Postgres+Redis
- Token-scoped CRUD for secrets/params
- OpenAPI exported to `openapi/openapi.yaml`
- Tests for tenancy isolation and crypto round-trip

---

## 2. `apps/web` — Next.js console

### Purpose

Human UI for self-host and hosted: manage firms (as allowed), projects, envs, tokens, secrets, parameters. Uses **Next.js SSR / RSC** to call the FastAPI backend — no direct DB.

### Tech

- Next.js (App Router), TypeScript
- Server-side fetch to API (server-only base URL + auth)
- Optional generated types from OpenAPI (`packages/openapi-types`)

### Folder plan

| Path | Plan |
|------|------|
| `app/` | Routes: login, dashboard, secrets, parameters, tokens, settings |
| `components/` | UI primitives and feature widgets |
| `lib/` | API client, session helpers, env config |

### Auth UX (assumption)

- Login → session cookie on the web app
- Server components/actions call FastAPI with a backend credential derived from session (user token or exchanged API token)
- Never expose long-lived firm admin tokens to the browser if avoidable; prefer short-lived session

### Phases

1. App shell + API health check from SSR
2. Login / session against API
3. List/create secrets (value reveal as explicit action)
4. Parameters browser (path hierarchy)
5. Token management
6. Hosted multi-firm polish (later)

### Done means

- Operator can manage secrets/params through UI against local Compose API
- No `DATABASE_URL` in web env

### Boundary

If a feature needs crypto or SQL, it belongs in `apps/api`, not here.

---

## 3. `apps/cli` — Python CLI

### Purpose

Terminal UX for bootstrap, CI, and power users: login/token config, secrets/params get/put, firm admin helpers.

### Tech

- Python, Typer (or Cyclopts), httpx
- Prefers calling **native HTTP API** (can depend on `sdks/python` once published, or thin local client early)

### Commands (v1 sketch)

```text
sm auth login / configure
sm secret list | get | put | delete
sm param list | get | put | delete
sm token create | list | revoke
sm admin bootstrap   # self-host first user/token
```

### Phases

1. Config file / env (`SM_BASE_URL`, `SM_TOKEN`)
2. Secrets + params commands
3. Bootstrap + token admin
4. Nice output (JSON flag for scripts)

### Done means

- `sm secret put/get` works against Compose API with a token

---

## 4. `apps/worker` — async worker

### Purpose

Background processing so the API stays thin: secret rotation steps, deferred re-encrypt, outbound webhooks (later).

### Tech

- Python, same domain/crypto patterns as API (shared installable package **inside api** or duplicated thin client — prefer Redis job payload + API internal endpoints to avoid a fat shared package early)
- Redis queue (e.g. ARQ / RQ / custom list+worker)

### Jobs (planned)

1. Rotation: create pending → set → test → finish (stage flips)
2. Dedicated-DB provision migrate (later)
3. Key re-wrap when firm KEK changes (later)

### Phases

1. Skeleton consumer + heartbeat
2. Rotation MVP wired from API enqueue
3. Retries, dead-letter, metrics

### Done means

- Enqueue from API; worker completes a rotation happy path in dev Compose

---

## 5. `sdks/python` — first-party Python SDK

### Purpose

Canonical client for apps: `base_url` + `token` → secrets and parameters. Used by end users and optionally by CLI.

### Tech

- Python package, httpx, Pydantic models
- Generated or hand-synced from `openapi/openapi.yaml`

### API sketch

```python
client = Client(base_url="https://…", token="…")
client.secrets.get("my/db/password")
client.parameters.get("/prod/api/db-host", decrypt=True)
```

### Phases

1. Auth header + secrets get/put/list
2. Parameters
3. Pagination / errors aligned with API
4. Publish to PyPI (when named)

### Done means

- README quickstart against Compose; CI imports and hits API smoke test

---

## 6. `sdks/dotnet` (later)

### Purpose

Same native API for .NET services.

### Plan

- Generate or hand-write from OpenAPI
- Mirror Python method names where sensible
- Separate versioning under `sdks/dotnet/`

Ship after Python SDK is stable.

---

## 7. `sdks/typescript` (later)

### Purpose

Node backends + optional typed helpers for `apps/web` (web may use generated types in `packages/` instead of full SDK).

### Plan

- OpenAPI generator → npm package
- Browser-safe build must not encourage embedding long-lived tokens in SPA; document server-side use

---

## 8. `sdks/go`, `sdks/java` (later)

Placeholder folders only when work starts. Same contract: native OpenAPI, token auth. No special crypto in SDKs beyond TLS.

---

## 9. `openapi/` — contract

### Purpose

Source of truth for native HTTP API.

### Contents

| File | Plan |
|------|------|
| `openapi.yaml` | Generated from FastAPI **or** hand-written then implemented — pick **FastAPI export** for v1 to avoid drift |
| `aws-compat.md` | List of supported SM actions, auth notes, differences from AWS |

### Process

- CI fails if committed `openapi.yaml` differs from exported spec
- `tools/gen-sdk.sh` reads this folder

---

## 10. `packages/openapi-types` (optional)

### Purpose

Generated TypeScript types for `apps/web` without publishing a full SDK.

### Plan

- Add when web needs typed client; keep package thin
- Do not put runtime secrets logic here

---

## 11. `deploy/` — run everywhere

### Purpose

Make self-host “super easy” and mirror hosted topology.

### `deploy/docker/`

Compose services:

| Service | Image / build |
|---------|----------------|
| `api` | `apps/api` |
| `web` | `apps/web` |
| `worker` | `apps/worker` (can start disabled in minimal profile) |
| `postgres` | official |
| `redis` | official |

`.env.example`: `DATABASE_URL`, `REDIS_URL`, `TENANCY_DB_MODE`, KMS settings, bootstrap token, `API_URL` for web SSR.

### `deploy/scripts/`

- migrate, bootstrap-admin, smoke-test (curl/SDK)

### `deploy/k8s/` (later)

Manifests / Helm when hosted hardens.

### Phases

1. api + postgres + redis
2. + web
3. + worker
4. Prod-ish notes (TLS, backups)

### Done means

- `docker compose up` → health UI + API + token bootstrap documented in README

---

## 12. `docs/` — documentation

| Path | Plan |
|------|------|
| `architecture/folder-design.md` | Monorepo layout (exists) |
| `architecture/project-plans.md` | This file |
| `architecture/encryption.md` | Later: DEK/KEK deep dive for contributors |
| `architecture/tenancy.md` | Later: shared vs dedicated |
| `self-host/` | Install, env reference, upgrade |
| `sdk/` | Quickstarts per language |

---

## 13. `tools/` — repo automation

| Script | Plan |
|--------|------|
| `gen-sdk.sh` | OpenAPI → Python (and later TS/Dotnet) stubs |
| `lint.sh` | ruff/mypy for Python apps; eslint for web |

Root `Makefile` targets: `up`, `down`, `test`, `migrate`, `openapi-gen`, `smoke`.

---

## Cross-project delivery phases

| Phase | Ships | Projects touched |
|-------|--------|------------------|
| **P0 Scaffold** | Empty apps, Compose postgres/redis, README | `apps/*` stubs, `deploy/`, `docs/` |
| **P1 Foundation** | Firms, tokens, secrets CRUD, crypto local | `apps/api`, `deploy`, tests |
| **P2 Clients** | CLI + Python SDK | `apps/cli`, `sdks/python`, `openapi/` |
| **P3 Parameters** | Native param API + SDK/CLI commands | `apps/api`, clients |
| **P4 Console** | Next.js SSR manage secrets/params/tokens | `apps/web` |
| **P5 boto3** | Narrow SM compat | `apps/api/aws_compat`, `openapi/aws-compat.md` |
| **P6 Hardening** | Audit, rate limits, dedicated DB, rotation worker | `apps/api`, `apps/worker` |
| **P7 Expand** | .NET/TS SDKs, hosted polish | `sdks/*`, `deploy/k8s` |

---

## Per-project ownership checklist (when implementing)

For each new folder under `apps/` or `sdks/`:

1. Own manifest (`pyproject.toml` / `package.json`)
2. Own Dockerfile **only if** it is a runnable service
3. CI job with path filter
4. Short README in that folder (how to run / publish)
5. No crossing the security boundary (web/sdk → DB)

---

## Related docs

- [Folder design](./folder-design.md)
- Product-level system design also lives in the Cursor plan `OSS Secrets Platform Design` (iteration source); this file is the in-repo plan of record for projects.
