# Initial work plan — public repo shell + API foundation

**Repo:** https://github.com/ergurjeetgrewal/secrets-manager (public)

## Done

- [x] MIT `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, README
- [x] `.gitignore` / `.gitattributes` / `.env.example`
- [x] `.github/CODEOWNERS` → `@ergurjeetgrewal`
- [x] PR + bug/feature issue templates
- [x] `require-main-dev.yml` gate on PRs into `main`
- [x] Dependabot + CodeRabbit config for `main-dev`
- [x] Cursor rules (release/PRs, naming, secrets)
- [x] Architecture docs under `docs/architecture/`
- [x] Branch **`main-dev`** + branch protection
- [x] `infra/` Postgres 16 + Redis 7 compose
- [x] `backend/` FastAPI: tenancy, tokens, crypto, secrets, parameters, audit
- [x] Alembic migration + pytest suite
- [x] GitHub Actions `backend-ci.yml` (Postgres + Redis services)
- [x] Committed `openapi/openapi.yaml`

## Locked product decisions

| Topic | Decision |
|-------|----------|
| Backend | FastAPI |
| API envelope | `{ status, message, data }` |
| Tenancy v1 | Single Postgres + `firm_id` in code |
| Encryption | Envelope AES-GCM + `KmsProvider` (LocalKms for dev) |
| Scope now | Infra + backend (+ OpenAPI); no Next.js UI yet |

## Next slices

1. Thin `sdks/python` client against native API
2. Self-host install notes under `docs/self-host/`
3. Narrow `aws_compat` stub (after native API hardened)
4. Frontend console (after API solid)
5. Confirm private vulnerability reporting in GitHub settings

## Related

- [Folder design](./folder-design.md)
- [Project plans](./project-plans.md)
- [Public repo bootstrap](./public-repo-bootstrap.md)
