from __future__ import annotations

import hashlib
import secrets


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def generate_token() -> str:
    return secrets.token_urlsafe(32)


ADMIN_SCOPES = "admin,secrets:read,secrets:write,params:read,params:write"


def parse_scopes(scopes: str) -> set[str]:
    return {s.strip() for s in scopes.split(",") if s.strip()}


def has_scope(scopes: str, required: str) -> bool:
    parsed = parse_scopes(scopes)
    if "admin" in parsed:
        return True
    return required in parsed
