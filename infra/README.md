# infra/

Local Postgres and Redis for secrets-manager development.

## Quick start

From the repo root:

```bash
docker compose -f infra/docker-compose.yml up -d
docker compose -f infra/docker-compose.yml ps
```

Copy [`.env.example`](../.env.example) to `.env` and point `DATABASE_URL` / `REDIS_URL` at these services.

## Services

| Service  | Image            | Host port | Credentials / notes                          |
|----------|------------------|-----------|-----------------------------------------------|
| Postgres | `postgres:16`    | `5432`    | user/pass `secrets` / `secrets`, db `secrets_manager` |
| Redis    | `redis:7-alpine` | `6379`    | no auth (local only)                          |

Both services have healthchecks. Stop with:

```bash
docker compose -f infra/docker-compose.yml down
```

Add `-v` to also remove named volumes (wipes data).
