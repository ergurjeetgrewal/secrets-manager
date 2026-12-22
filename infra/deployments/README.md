# Review / staging deploy config

Prosbro-style split for **main-dev review** on the personal host (not production `main`).

| File | Committed? | Role |
|------|------------|------|
| [`review.env`](./review.env) | Yes | Non-secret ports, image tag, firm slug, compose project name |
| `stack.secrets.env` (on host, or written by CI) | **No** | Real secret values from GitHub Environment `review` |
| [`../docker-compose.yml`](../docker-compose.yml) | Yes | Local **dev** Postgres/Redis only (host ports 5432/6379) |

There is no AWS SSM / `secrets_loader` in this repo yet. Review secrets are env vars (GitHub → host), same shape as Prosbro’s `stack.secrets.env` inject step. cloudflared (if used) is **transport only** — tunnel credentials stay on the host/CF dashboard, not in this file.

## GitHub Environment `review` vs `review.env`

Prefer a GitHub **Environment** named `review` (or `staging`) so secrets are scoped to that deploy. Repo-level Secrets work too; use the same names.

| Name | Purpose | Where |
|------|---------|--------|
| `SSH_HOST` | Personal box hostname/IP for deploy | GitHub Secret (`review`) |
| `SSH_USER` | SSH login user | GitHub Secret (`review`) |
| `SSH_KEY` | Deploy private key (PEM) | GitHub Secret (`review`) |
| `GHCR_USER` | Pull images from GHCR | GitHub Secret (`review`) |
| `GHCR_PULL_TOKEN` | GHCR read token / PAT | GitHub Secret (`review`) |
| `POSTGRES_PASSWORD` | Postgres password; must match `DATABASE_URL` password segment | GitHub Secret (`review`) |
| `SM_BOOTSTRAP_ADMIN_TOKEN` | First-boot admin Bearer token (plaintext once; store hash in DB) | GitHub Secret (`review`) |
| `SM_LOCAL_KEK_BASE64` | Base64 32-byte master KEK for LocalKmsProvider | GitHub Secret (`review`) |
| `COMPOSE_PROJECT_NAME` | Isolate compose project (`secrets-manager-review`) | `review.env` |
| `TAG` | Image tag (`main-dev`) | `review.env` |
| `IMAGE_OWNER` | GHCR owner/namespace | `review.env` (placeholder until set) |
| `APP_ENV` | Label (`review`) | `review.env` |
| `API_PORT` | Host bind for API (`18200`) | `review.env` |
| `POSTGRES_HOST_PORT` | Host bind for Postgres (`5435`) | `review.env` |
| `REDIS_HOST_PORT` | Host bind for Redis (`6381`) | `review.env` |
| `DATABASE_URL` | SQLAlchemy URL (password = `CHANGE_ME` in git) | Template in `review.env`; real password via secret / substituted URL |
| `REDIS_URL` | Redis URL inside compose network | `review.env` |
| `SM_APP_NAME` | App title | `review.env` |
| `SM_DEBUG` | Debug flag (`false` on review) | `review.env` |
| `SM_CORS_ORIGINS` | CORS allowlist | `review.env` |
| `SM_TENANCY_DB_MODE` | `shared` for v1 | `review.env` |
| `SM_BOOTSTRAP_FIRM_NAME` | Default firm display name | `review.env` |
| `SM_BOOTSTRAP_FIRM_SLUG` | Default firm slug | `review.env` |

Optional later (not required for a minimal review API): `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `AWS_PARAMETER_PATH`, `USE_AWS_SECRETS` — Prosbro uses these with SSM; secrets-manager has no loader yet.

## How Prosbro plugs secrets in (reference)

Prosbro copies `infra/deployments/{channel}.env` → remote `stack.env`, writes GitHub Secrets into `stack.secrets.env`, then:

```bash
docker compose --env-file stack.env --env-file stack.secrets.env up -d
```

A future secrets-manager `deploy-review` workflow should do the same: scp `review.env` as `stack.env`, materialize secrets into `stack.secrets.env`, never commit the latter.

## Generate review secrets (once, offline)

```bash
# SM_LOCAL_KEK_BASE64
python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"

# SM_BOOTSTRAP_ADMIN_TOKEN / POSTGRES_PASSWORD
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Store outputs only in GitHub Environment `review` (or local `stack.secrets.env` with mode `0600`).

## cloudflared

Tunnel / hostname config is outside this inventory. Point the tunnel at `127.0.0.1:${API_PORT}` when the API container exists. Do not put Cloudflare API tokens in `review.env`.
