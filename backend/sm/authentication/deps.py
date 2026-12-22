from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from sm.authentication.models import ApiToken
from sm.authentication.tokens import has_scope, hash_token
from sm.db import get_db
from sm.response import api_response


@dataclass
class AuthContext:
    token: ApiToken
    firm_id: str
    scopes: str

    def require(self, scope: str) -> bool:
        return has_scope(self.scopes, scope)


def _extract_bearer(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1].strip() or None


def require_auth(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> AuthContext:
    raw = _extract_bearer(authorization)
    if raw is None:
        # FastAPI Depends can't return Response easily for 401 — raise via HTTPException
        from fastapi import HTTPException

        raise HTTPException(
            status_code=401,
            detail={"status": 401, "message": "Missing or invalid Authorization header", "data": None},
        )
    token = (
        db.query(ApiToken)
        .filter(ApiToken.token_hash == hash_token(raw), ApiToken.revoked_at.is_(None))
        .one_or_none()
    )
    if token is None:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=401,
            detail={"status": 401, "message": "Invalid API token", "data": None},
        )
    return AuthContext(token=token, firm_id=token.firm_id, scopes=token.scopes)


def require_admin(auth: AuthContext = Depends(require_auth)) -> AuthContext:
    if not auth.require("admin"):
        from fastapi import HTTPException

        raise HTTPException(
            status_code=403,
            detail={"status": 403, "message": "Admin scope required", "data": None},
        )
    return auth


def require_scope(scope: str):
    def _dep(auth: AuthContext = Depends(require_auth)) -> AuthContext:
        if not auth.require(scope):
            from fastapi import HTTPException

            raise HTTPException(
                status_code=403,
                detail={"status": 403, "message": f"Missing scope: {scope}", "data": None},
            )
        return auth

    return _dep


# Silence unused import lint when api_response is kept for future envelope helpers
_ = api_response
