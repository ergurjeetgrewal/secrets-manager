# Initial work plan — public repo shell

**Goal of this slice:** make `secrets-manager` a proper public GitHub repository with contribution, security, and branch gates — **before** backend code.

**Repo:** https://github.com/ergurjeetgrewal/secrets-manager (public)

## Done in this slice

- [x] MIT `LICENSE`
- [x] `SECURITY.md` + issue template link to private advisories
- [x] `CONTRIBUTING.md` (`main-dev` → `main` model)
- [x] README stub + architecture docs index
- [x] `.gitignore` / `.gitattributes` / `.env.example`
- [x] `.github/CODEOWNERS` → `@ergurjeetgrewal`
- [x] PR + bug/feature issue templates
- [x] `require-main-dev.yml` gate on PRs into `main`
- [x] Dependabot (github-actions → `main-dev`)
- [x] CodeRabbit config for `main-dev`
- [x] Cursor rules (release/PRs, naming, secrets)
- [x] Architecture docs under `docs/architecture/`

## Maintainer follow-up (GitHub UI — do once)

1. Create branch **`main-dev`** (pushed with initial content).
2. **Branch protection — `main`:**
   - Require pull request
   - Require status check: `Require main-dev` / job `check-source-branch`
   - Require review from CODEOWNERS
   - Restrict who can push; block force-push
3. **Branch protection — `main-dev`:**
   - Require pull request + CODEOWNERS (recommended)
   - Block force-push
4. Enable **Private vulnerability reporting** (Settings → Code security).
5. (Optional) Connect CodeRabbit to the repo.
6. (Later) Add GitHub Environments `testpypi` / `pypi` / `npm-*` when publish workflows land.

## Next slice (not this PR)

1. Lock remaining product decisions (package name, FastAPI vs Django, API envelope).
2. Scaffold `infra/` (Postgres + Redis compose).
3. Scaffold `backend/` + Swagger/OpenAPI — API-first testing.
4. Then CLI / Python SDK; frontend after API is solid.

## Reference

Patterns copied from `multi-dbs-mcp` (`db_mcp` local tree). See [public-repo-bootstrap.md](./public-repo-bootstrap.md).
