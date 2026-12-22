from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from sm.authentication.deps import AuthContext, require_admin, require_auth
from sm.authentication.models import ApiToken
from sm.authentication.schemas import TokenCreate, TokenCreated, TokenOut
from sm.authentication.tokens import generate_token, hash_token
from sm.db import get_db
from sm.response import api_response
from sm.tenancy.queryset import firm_query

router = APIRouter(prefix="/api/v1/tokens", tags=["tokens"])


@router.get("")
def list_tokens(
    auth: AuthContext = Depends(require_admin),
    db: Session = Depends(get_db),
):
    rows = db.scalars(firm_query(ApiToken, auth.firm_id)).all()
    data = [TokenOut.model_validate(t).model_dump(mode="json") for t in rows]
    return api_response(status=200, message="OK", data=data)


@router.post("")
def create_token(
    body: TokenCreate,
    auth: AuthContext = Depends(require_admin),
    db: Session = Depends(get_db),
):
    raw = generate_token()
    token = ApiToken(
        firm_id=auth.firm_id,
        name=body.name,
        token_hash=hash_token(raw),
        scopes=body.scopes,
        is_bootstrap=False,
    )
    db.add(token)
    db.commit()
    db.refresh(token)
    out = TokenCreated(
        **TokenOut.model_validate(token).model_dump(),
        token=raw,
    )
    return api_response(status=201, message="Token created", data=out.model_dump(mode="json"))


@router.delete("/{token_id}")
def revoke_token(
    token_id: str,
    auth: AuthContext = Depends(require_admin),
    db: Session = Depends(get_db),
):
    token = db.scalars(
        firm_query(ApiToken, auth.firm_id).where(ApiToken.id == token_id)
    ).one_or_none()
    if token is None:
        return api_response(status=404, message="Token not found", data=None)
    if token.revoked_at is None:
        token.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return api_response(status=200, message="Token revoked", data=None)


@router.get("/me")
def token_me(auth: AuthContext = Depends(require_auth)):
    return api_response(
        status=200,
        message="OK",
        data=TokenOut.model_validate(auth.token).model_dump(mode="json"),
    )
