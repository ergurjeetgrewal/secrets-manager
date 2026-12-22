# Public repo bootstrap (from `db_mcp` / multi-dbs-mcp)

Before product code, mirror the **open-source control plane** already proven in [`/home/gurjeet/projects/db_mcp`](/home/gurjeet/projects/db_mcp) (GitHub: `ergurjeetgrewal/multi-dbs-mcp`).

This file is the checklist for `secrets_manager`. Adapt names once the public product name is chosen.

---

## Branch model (review)

```text
feature / fork branch  →  PR  →  main-dev  →  PR  →  main
```

| Rule | How `db_mcp` enforces it |
|------|---------------------------|
| All feature/fix work targets **`main-dev`** | Docs + PR template + Dependabot `target-branch: main-dev` + CodeRabbit `base_branches` |
| **`main` only accepts PRs from `main-dev`** | Workflow [`.github/workflows/require-main-dev.yml`](file:///home/gurjeet/projects/db_mcp/.github/workflows/require-main-dev.yml) fails otherwise |
| Code owners must approve | [`.github/CODEOWNERS`](file:///home/gurjeet/projects/db_mcp/.github/CODEOWNERS) → `* @ergurjeetgrewal` |
| Promote release with **merge commit** (not squash) | Documented in CONTRIBUTING + `.cursor/rules/release-and-prs.mdc` so ancestry stays mergeable |
| Staging vs production publish | Push `main-dev` → TestPyPI / npm `@next`; push `main` → PyPI / npm `@latest` |

### Verdict

This model is **solid** for a secrets product:

- Contributors never land straight on production.
- `require-main-dev.yml` is a hard gate (not just documentation).
- Trusted Publisher environments (`testpypi` / `pypi` / `npm-staging` / `npm`) match the branch split.
- CODEOWNERS keeps you on every PR.

### Gaps to close when copying (recommended)

1. **GitHub branch protection** (repo settings, not only CI):
   - `main`: require PR, require status check `Require main-dev`, require CODEOWNERS review, no direct push, dismiss stale reviews.
   - `main-dev`: require PR + CODEOWNERS (and CI when you add tests); allow admins carefully.
2. **Optional:** block force-push on both branches.
3. **Optional:** GitHub Action that fails PRs into `main-dev` if title/body omit the PR template checkboxes (soft).
4. For a monorepo later: path-filtered CODEOWNERS (`backend/` vs `sdks/python/`) once multiple maintainers exist — start with `* @you` like `db_mcp`.

### Flow diagram

```mermaid
flowchart LR
  Feat[feature_branch] -->|PR_plus_CODEOWNERS| MainDev[main-dev]
  MainDev -->|CI_TestPyPI_npm_next| Staging[Staging_registries]
  MainDev -->|PR_merge_commit_only| Main[main]
  Main -->|CI_PyPI_npm_latest| Prod[Production_registries]
  Gate[require-main-dev.yml] -.->|rejects_non_main-dev_head| Main
```

---

## Files / folders to add before product code

Copy patterns from `db_mcp`; replace product strings when naming is final.

### Root legal & community

| Path | Purpose | Source pattern |
|------|---------|----------------|
| `LICENSE` | MIT | `db_mcp/LICENSE` (copyright line → new product contributors) |
| `SECURITY.md` | Private vuln reporting + SLA | `db_mcp/SECURITY.md` — point at `…/security/advisories/new` |
| `CONTRIBUTING.md` | Branch model, setup, publish, naming table | `db_mcp/CONTRIBUTING.md` |
| `README.md` | Badges, quick start, license | Skeleton OK until backend exists |
| `.gitignore` | `.env`, venv, dist, IDE, secrets paths | Start from `db_mcp` + Prosbro frontend ignores |
| `.gitattributes` | `text eol=lf` (critical for npm bins later) | `db_mcp/.gitattributes` |

### GitHub meta

| Path | Purpose |
|------|---------|
| `.github/CODEOWNERS` | `* @ergurjeetgrewal` (or org team) |
| `.github/PULL_REQUEST_TEMPLATE.md` | Target `main-dev` vs `main-dev→main` checkboxes |
| `.github/ISSUE_TEMPLATE/config.yml` | Disable blind issues for security; link advisories |
| `.github/ISSUE_TEMPLATE/bug_report.yml` | Structured bugs; redact secrets |
| `.github/ISSUE_TEMPLATE/feature_request.yml` | Structured features |
| `.github/dependabot.yml` | `target-branch: main-dev`; add `pip`, `npm` (frontend/sdk), later `github-actions` |
| `.github/workflows/require-main-dev.yml` | **Copy as-is** (gate PRs into `main`) |

### Publish (when first SDK exists — scaffold early, enable later)

| Path | Purpose |
|------|---------|
| `.github/workflows/publish-python.yml` | `main-dev` → TestPyPI (`.devN` stamp); `main` → PyPI; OIDC Trusted Publisher |
| `.github/workflows/publish-npm.yml` | Same split → npm `next` / `latest` (when TS SDK or shim exists) |

**Maintainer one-time setup (from `db_mcp` lessons):**

- GitHub Environments: `testpypi`, `pypi`, `npm-staging`, `npm`
- PyPI / TestPyPI Trusted Publishers bound to workflow filename + environment
- npm: first interactive publish once, then Trusted Publisher; **never** put `NPM_TOKEN` in CI if account has 2FA (OIDC only)
- Align versions across `pyproject.toml`, package `__init__` / `package.json`, and any registry metadata

### Agent / review tooling

| Path | Purpose |
|------|---------|
| `.coderabbit.yaml` | Auto-review PRs with `base_branches: ["^main-dev$"]` |
| `.cursor/rules/release-and-prs.mdc` | Always-on: PRs to `main-dev`, merge-commit promote, immutable versions |
| `.cursor/rules/naming.mdc` | Repo vs import vs PyPI/npm vs env prefix table |
| `.agents/rules/` | Optional Prosbro-style rules (tenancy, no plaintext in logs) |

### Env & assets (minimal before code)

| Path | Purpose |
|------|---------|
| `.env.example` | Non-secret keys only (`DATABASE_URL`, `REDIS_URL`, …) |
| `assets/logo/` | Optional early; helps README like `db_mcp` |

### Explicitly later (not blocking day-0 OSS shell)

- Full `backend/` / `frontend/` / `infra/` product code
- `openapi/` once FastAPI/Django swagger exists
- `sdks/python` publish workflow activation after first package layout
- `CODE_OF_CONDUCT.md` (nice-to-have; `db_mcp` does not have one)
- Glama / MCP `server.json` — only if this product is an MCP server (secrets manager is not)

---

## Naming table (fill before first publish)

Copy the `db_mcp` discipline: **do not unify** these without an explicit rename.

| Layer | `db_mcp` example | Secrets product (fill in) |
|-------|------------------|---------------------------|
| GitHub repo | `multi-dbs-mcp` | TBD |
| Python import | `db_mcp` | TBD |
| PyPI / npm name | `multi-dbs-mcp` | TBD |
| Env prefix | `DB_MCP_*` | TBD (e.g. `SM_*`) |
| LICENSE author line | `multi-dbs-mcp contributors` | TBD |

---

## Day-0 ordered checklist

1. Create GitHub repo; default branch **`main`**; create **`main-dev`**; set default collaboration branch docs to `main-dev`.
2. Add branch protection + CODEOWNERS + `require-main-dev.yml`.
3. Commit MIT `LICENSE`, `SECURITY.md`, `CONTRIBUTING.md`, README stub, `.gitignore`, `.gitattributes`.
4. Add issue/PR templates + Dependabot + CodeRabbit config.
5. Add `.cursor/rules` (release + naming) and architecture docs already in `docs/`.
6. Enable GitHub private vulnerability reporting.
7. **Then** scaffold `infra/` (Postgres/Redis) + `backend/` + Swagger — still opening PRs only into `main-dev`.

---

## Related docs

- [Folder design](./folder-design.md)
- [Project plans](./project-plans.md)
