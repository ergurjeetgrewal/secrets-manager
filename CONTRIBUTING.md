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

Details will grow as the backend lands. For now:

```bash
git clone https://github.com/ergurjeetgrewal/secrets-manager.git
cd secrets-manager
git checkout main-dev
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
| Published packages | TBD per language under `sdks/` |
| Env prefix | TBD (documented when backend lands) |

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
