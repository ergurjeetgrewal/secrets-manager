#!/usr/bin/env python3
"""Export FastAPI OpenAPI schema to openapi/openapi.yaml."""

from __future__ import annotations

import base64
import os
import sys
from pathlib import Path

# Ensure backend root is on path when run as a script
BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault("SM_DEBUG", "true")
os.environ.setdefault("SM_LOCAL_KEK_BASE64", base64.b64encode(b"t" * 32).decode())
os.environ.setdefault("SM_BOOTSTRAP_ADMIN_TOKEN", "openapi-export")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

import yaml  # noqa: E402
from sm.main import create_app  # noqa: E402


def main() -> None:
    app = create_app()
    spec = app.openapi()
    out_dir = REPO_ROOT / "openapi"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "openapi.yaml"
    path.write_text(yaml.dump(spec, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"Wrote {path}")


if __name__ == "__main__":
    main()
