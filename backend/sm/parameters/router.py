from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from sm.authentication.deps import AuthContext, require_scope
from sm.crypto.envelope import EnvelopeCrypto
from sm.db import get_db
from sm.deps import get_envelope_crypto
from sm.parameters import service
from sm.parameters.schemas import ParameterPut
from sm.response import api_response

router = APIRouter(prefix="/api/v1/parameters", tags=["parameters"])


@router.put("")
def put_parameter(
    body: ParameterPut,
    auth: AuthContext = Depends(require_scope("params:write")),
    db: Session = Depends(get_db),
    crypto: EnvelopeCrypto = Depends(get_envelope_crypto),
):
    try:
        row = service.put_parameter(
            db,
            firm_id=auth.firm_id,
            actor_token_id=auth.token.id,
            name=body.name,
            param_type=body.type,
            value=body.value,
            description=body.description,
            overwrite=body.overwrite,
            crypto=crypto,
        )
    except ValueError as exc:
        return api_response(status=409, message=str(exc), data=None)
    return api_response(
        status=200,
        message="Parameter saved",
        data=service.parameter_to_out(row, include_value=False),
    )


@router.get("")
def list_parameters(
    path: str | None = Query(default=None, description="Path prefix, e.g. /prod"),
    recursive: bool = Query(default=True),
    auth: AuthContext = Depends(require_scope("params:read")),
    db: Session = Depends(get_db),
):
    rows = service.list_parameters(db, firm_id=auth.firm_id, path=path, recursive=recursive)
    return api_response(
        status=200,
        message="OK",
        data=[service.parameter_to_out(r, include_value=False) for r in rows],
    )


@router.get("/{name:path}")
def get_parameter(
    name: str,
    with_decryption: bool = Query(default=False),
    auth: AuthContext = Depends(require_scope("params:read")),
    db: Session = Depends(get_db),
    crypto: EnvelopeCrypto = Depends(get_envelope_crypto),
):
    # FastAPI path params omit leading slash; Parameter names are rooted at /
    if not name.startswith("/"):
        name = "/" + name
    try:
        row, value = service.get_parameter(
            db,
            firm_id=auth.firm_id,
            actor_token_id=auth.token.id,
            name=name,
            with_decryption=with_decryption,
            crypto=crypto,
        )
    except LookupError as exc:
        return api_response(status=404, message=str(exc), data=None)
    return api_response(
        status=200,
        message="OK",
        data=service.parameter_to_out(row, value=value, include_value=True),
    )


@router.delete("/{name:path}")
def delete_parameter(
    name: str,
    auth: AuthContext = Depends(require_scope("params:write")),
    db: Session = Depends(get_db),
):
    if not name.startswith("/"):
        name = "/" + name
    try:
        service.delete_parameter(
            db,
            firm_id=auth.firm_id,
            actor_token_id=auth.token.id,
            name=name,
        )
    except LookupError as exc:
        return api_response(status=404, message=str(exc), data=None)
    return api_response(status=200, message="Parameter deleted", data=None)
