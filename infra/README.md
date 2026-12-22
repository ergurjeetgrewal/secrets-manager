# infra/

Local Postgres and Redis for secrets-manager development, plus **review/staging** deploy env templates.

| Path | Purpose |
|------|---------|
| [`docker-compose.yml`](./docker-compose.yml) | Local data services (Postgres 16, Redis 7) |
| [`deployments/review.env`](./deployments/review.env) | Committed non-secret defaults for main-dev review on the personal host |
| [`deployments/README.md`](./deployments/README.md) | GitHub Secrets vs file keys inventory |

## Local quick start

From the repo root:

```bash
docker compose -f infra/docker-compose.yml up -d
docker compose -f infra/docker-compose.yml ps
```

Copy [`.env.example`](../.env.example) to `.env` and point `DATABASE_URL` / `REDIS_URL` at these services.

## Services (local compose)

| Service  | Image            | Host port | Credentials / notes                          |
|----------|------------------|-----------|-----------------------------------------------|
| Postgres | `postgres:16`    | `5432`    | user/pass `secrets` / `secrets`, db `secrets_manager` |
| Redis    | `redis:7-alpine` | `6379`    | no auth (local only)                          |

Both services have healthchecks. Stop with:

```bash
docker compose -f infra/docker-compose.yml down
```

Add `-v` to also remove named volumes (wipes data).

## Review / staging (main-dev)

Not the same as local compose ports. See [`deployments/README.md`](./deployments/README.md) for the Prosbro-style split (`review.env` + GitHub Environment `review` secrets). Production `main` deploy is out of scope here.
