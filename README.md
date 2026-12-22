# secrets-manager

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Open-source **Secrets Manager** and **Parameter Store** — self-hostable API first, hosted option later, with SDKs (Python, and more) so clients only need a base URL and a token.

> Early stage: public repository bootstrap and architecture docs. Backend + Swagger next.

## Status

| Area | State |
|------|--------|
| Public repo / MIT / contribution & security docs | Done |
| Architecture docs | In [`docs/architecture/`](docs/architecture/) |
| Backend + OpenAPI/Swagger | Planned (next) |
| SDKs / CLI / frontend | After API |

## Branch model

```text
feature  →  PR  →  main-dev  →  PR  →  main
```

Open PRs against **`main-dev`**. Only `main-dev` may merge into `main`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Docs

- [Folder design](docs/architecture/folder-design.md)
- [Project plans](docs/architecture/project-plans.md)
- [Public repo bootstrap](docs/architecture/public-repo-bootstrap.md)

## License

[MIT](LICENSE)

## Security

See [SECURITY.md](SECURITY.md). Do not open public issues for vulnerabilities.
