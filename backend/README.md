# backend/

FastAPI system of record for secrets-manager: firms, API tokens, secrets, parameters, envelope encryption, and audit.

## Requirements

- Python 3.12+
- Postgres 16 + Redis 7 (`infra/docker-compose.yml`)

## Setup

```bash
# from repo root
docker compose -f infra/docker-compose.yml up -d
cp ../.env.example ../.env   # or backend/.env — settings load both

cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# generate a local KEK if empty
python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"
# set SM_LOCAL_KEK_BASE64 and SM_BOOTSTRAP_ADMIN_TOKEN in env

alembic upgrade head
uvicorn sm.main:app --reload --host 0.0.0.0 --port 8000
```

Swagger UI: http://127.0.0.1:8000/docs

Auth: `Authorization: Bearer <token>` (bootstrap token from `SM_BOOTSTRAP_ADMIN_TOKEN`).

## Tests

```bash
cd backend
pip install -e ".[dev]"
pytest
```

Unit tests use SQLite in-memory by default. To exercise Postgres:

```bash
export SM_TEST_DATABASE_URL=postgresql+psycopg://secrets:secrets@127.0.0.1:5432/secrets_manager_test
pytest
```

## Layout

| Package | Role |
|---------|------|
| `sm/` | Settings, app factory, DB/Redis, response envelope |
| `tenancy/` | Firm model + firm-scoped helpers |
| `authentication/` | Hashed API tokens |
| `crypto/` | Envelope AES-GCM + `LocalKmsProvider` |
| `secrets/` | Secret versions + CURRENT/PENDING/PREVIOUS stages |
| `parameters/` | STRING / STRING_LIST / SECURE_STRING |
| `audit/` | Basic action log (no plaintext values) |
