# secrets-manager

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Open-source **Secrets Manager** and **Parameter Store** — self-hostable API first, hosted option later, with SDKs (Python, and more) so clients only need a base URL and a token.

## Status

| Area | State |
|------|--------|
| Public repo / MIT / contribution & security docs | Done |
| Architecture docs | In [`docs/architecture/`](docs/architecture/) |
| `infra/` Postgres 16 + Redis 7 | Done |
| Backend FastAPI + OpenAPI/Swagger | Done (native API) |
| SDKs (Python, TypeScript, Go, .NET, Java) | Done — see [`sdks/`](sdks/) |
| CLI / frontend | Later |

## Quick start (local)

```bash
# data services
docker compose -f infra/docker-compose.yml up -d

# env
cp .env.example .env
# set SM_LOCAL_KEK_BASE64 (see .env.example) and SM_BOOTSTRAP_ADMIN_TOKEN

cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn sm.main:app --reload --host 0.0.0.0 --port 8000
```

- Swagger UI: http://127.0.0.1:8000/docs
- Auth header: `Authorization: Bearer <SM_BOOTSTRAP_ADMIN_TOKEN>`
- OpenAPI contract: [`openapi/openapi.yaml`](openapi/openapi.yaml)

### Tests

```bash
cd backend
pytest
```

Tests use SQLite by default (no Docker required). CI runs the same suite against Postgres + Redis services.

## Branch model

```text
feature  →  PR  →  main-dev  →  PR  →  main
```

Open PRs against **`main-dev`**. Only `main-dev` may merge into `main`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Docs

- [Folder design](docs/architecture/folder-design.md)
- [Project plans](docs/architecture/project-plans.md)
- [Backend README](backend/README.md)
- [Infra README](infra/README.md)

## License

[MIT](LICENSE)

## Security

See [SECURITY.md](SECURITY.md). Do not open public issues for vulnerabilities.
