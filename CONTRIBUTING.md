# Contributing to secrets-manager

Thanks for helping improve **secrets-manager**.

## Branch model

```text
feature / fork branch  →  PR  →  main-dev  →  PR  →  main
```

- Open pull requests against **`main-dev`**.
- Do **not** open feature PRs directly against `main`.
- `main` only accepts PRs from **`main-dev`** (release gate).
- Prefer **Create a merge commit** (not squash) when promoting `main-dev` → `main`.

## Setup

```bash
git clone https://github.com/ergurjeetgrewal/secrets-manager.git
cd secrets-manager
git checkout main-dev

docker compose -f infra/docker-compose.yml up -d
cp .env.example .env   # set SM_LOCAL_KEK_BASE64 + SM_BOOTSTRAP_ADMIN_TOKEN

cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn sm.main:app --reload --port 8000
```

Run tests from `backend/`:

```bash
pytest
```

Architecture notes live under [`docs/architecture/`](docs/architecture/).

## Making changes

1. Branch from `main-dev`:
   ```bash
   git checkout main-dev
   git pull
   git checkout -b your-feature-name
   ```
2. Make focused commits.
3. Push and open a PR into **`main-dev`**.
4. Fill in the PR template (summary + test plan).

## Repository layout (planned)

See [docs/architecture/folder-design.md](docs/architecture/folder-design.md). High level:

```text
backend/          # API (Swagger-first)
frontend/         # Next.js console (after API)
infra/            # Postgres, Redis, compose
sdks/             # Publishable clients (PyPI, npm, …)
openapi/          # API contract
docs/             # Architecture and guides
```

## Naming (public vs internal)

| Layer | Name |
|-------|------|
| GitHub repo | `secrets-manager` |
| Python API package | `sm` (install: `secrets-manager-api`) |
| Published SDKs | TBD per language under `sdks/` |
| Env prefix | `SM_*` (plus `DATABASE_URL` / `REDIS_URL`) |

## Publish (maintainers)

Production publish will follow the same pattern as other projects in this org:

1. Land work on **`main-dev`** (staging registries when packages exist).
2. Promote **`main-dev` → `main`** with a merge commit.
3. CI publishes to production registries via Trusted Publishers.

Do **not** publish from a contributor machine unless CI is broken and owners approve.

## Code owners

Changes require review from the code owners listed in [`.github/CODEOWNERS`](.github/CODEOWNERS).

## Security

Do not file public issues for vulnerabilities. See [SECURITY.md](SECURITY.md).
