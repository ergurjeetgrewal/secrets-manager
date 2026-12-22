from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from sm.authentication.deps import AuthContext, require_scope
from sm.crypto.envelope import EnvelopeCrypto
from sm.db import get_db
from sm.deps import get_envelope_crypto
from sm.response import api_response
from sm.secrets import service
from sm.secrets.schemas import SecretCreate, SecretPutValue, SecretValueOut

router = APIRouter(prefix="/api/v1/secrets", tags=["secrets"])


@router.post("")
def create_secret(
    body: SecretCreate,
    auth: AuthContext = Depends(require_scope("secrets:write")),
    db: Session = Depends(get_db),
    crypto: EnvelopeCrypto = Depends(get_envelope_crypto),
):
    try:
        secret = service.create_secret(
            db,
            firm_id=auth.firm_id,
            actor_token_id=auth.token.id,
            name=body.name,
            description=body.description,
            secret_string=body.secret_string,
            crypto=crypto,
        )
    except ValueError as exc:
        return api_response(status=409, message=str(exc), data=None)
    return api_response(status=201, message="Secret created", data=service.secret_to_out(secret))


@router.get("")
def list_secrets(
    auth: AuthContext = Depends(require_scope("secrets:read")),
    db: Session = Depends(get_db),
):
    rows = service.list_secrets(db, firm_id=auth.firm_id)
    return api_response(
        status=200,
        message="OK",
        data=[service.secret_to_out(s) for s in rows],
    )


@router.get("/{name:path}")
def describe_or_get_secret(
    name: str,
    with_value: bool = Query(default=False),
    version: int | None = Query(default=None),
    stage: str | None = Query(default=None),
    auth: AuthContext = Depends(require_scope("secrets:read")),
    db: Session = Depends(get_db),
    crypto: EnvelopeCrypto = Depends(get_envelope_crypto),
):
    if not with_value:
        secret = service._load_secret(db, auth.firm_id, name)
        if secret is None:
            return api_response(status=404, message="Secret not found", data=None)
        return api_response(status=200, message="OK", data=service.secret_to_out(secret))

    try:
        secret, ver, resolved_stage = service.get_secret_value(
            db,
            firm_id=auth.firm_id,
            actor_token_id=auth.token.id,
            name=name,
            version=version,
            stage=stage,
            crypto=crypto,
        )
    except LookupError as exc:
        return api_response(status=404, message=str(exc), data=None)

    plaintext = crypto.decrypt(
        firm_id=auth.firm_id,
        ciphertext=ver.ciphertext,
        wrapped_dek=ver.wrapped_dek,
        nonce=ver.nonce,
    ).decode("utf-8")
    out = SecretValueOut(
        name=secret.name,
        version=ver.version,
        stage=resolved_stage,
        secret_string=plaintext,
    )
    return api_response(status=200, message="OK", data=out.model_dump())


@router.put("/{name:path}")
def put_secret_value(
    name: str,
    body: SecretPutValue,
    auth: AuthContext = Depends(require_scope("secrets:write")),
    db: Session = Depends(get_db),
    crypto: EnvelopeCrypto = Depends(get_envelope_crypto),
):
    try:
        secret = service.put_secret_value(
            db,
            firm_id=auth.firm_id,
            actor_token_id=auth.token.id,
            name=name,
            secret_string=body.secret_string,
            promote_to_current=body.promote_to_current,
            crypto=crypto,
        )
    except LookupError as exc:
        return api_response(status=404, message=str(exc), data=None)
    return api_response(status=200, message="Secret updated", data=service.secret_to_out(secret))


@router.delete("/{name:path}")
def delete_secret(
    name: str,
    auth: AuthContext = Depends(require_scope("secrets:write")),
    db: Session = Depends(get_db),
):
    try:
        service.delete_secret(
            db,
            firm_id=auth.firm_id,
            actor_token_id=auth.token.id,
            name=name,
        )
    except LookupError as exc:
        return api_response(status=404, message=str(exc), data=None)
    return api_response(status=200, message="Secret deleted", data=None)
