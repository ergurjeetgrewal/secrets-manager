from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session

from sm.audit.service import record_audit
from sm.crypto.envelope import EnvelopeCrypto
from sm.parameters.models import (
    PARAM_SECURE_STRING,
    PARAM_STRING,
    PARAM_STRING_LIST,
    Parameter,
)
from sm.tenancy.queryset import firm_query


def _get(db: Session, firm_id: str, name: str) -> Parameter | None:
    return db.scalars(firm_query(Parameter, firm_id).where(Parameter.name == name)).one_or_none()


def put_parameter(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    name: str,
    param_type: str,
    value: str,
    description: str | None,
    overwrite: bool,
    crypto: EnvelopeCrypto,
) -> Parameter:
    existing = _get(db, firm_id, name)
    if existing is not None and not overwrite:
        raise ValueError("Parameter already exists")

    ciphertext = wrapped_dek = nonce = None
    value_text: str | None = value

    if param_type == PARAM_SECURE_STRING:
        payload = crypto.encrypt(firm_id=firm_id, plaintext=value.encode("utf-8"))
        ciphertext = payload.ciphertext
        wrapped_dek = payload.wrapped_dek
        nonce = payload.nonce
        value_text = None
    elif param_type not in (PARAM_STRING, PARAM_STRING_LIST):
        raise ValueError(f"Unsupported parameter type: {param_type}")

    if existing is None:
        row = Parameter(
            firm_id=firm_id,
            name=name,
            param_type=param_type,
            description=description,
            value_text=value_text,
            ciphertext=ciphertext,
            wrapped_dek=wrapped_dek,
            nonce=nonce,
            version=1,
        )
        db.add(row)
        db.flush()
        action = "parameter.create"
    else:
        existing.param_type = param_type
        existing.description = description
        existing.value_text = value_text
        existing.ciphertext = ciphertext
        existing.wrapped_dek = wrapped_dek
        existing.nonce = nonce
        existing.version += 1
        existing.updated_at = datetime.now(timezone.utc)
        row = existing
        action = "parameter.put"

    record_audit(
        db,
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action=action,
        resource_type="parameter",
        resource_id=row.id,
        detail={"name": name, "type": param_type},
    )
    db.commit()
    db.refresh(row)
    return row


def get_parameter(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    name: str,
    with_decryption: bool,
    crypto: EnvelopeCrypto,
) -> tuple[Parameter, str | None]:
    row = _get(db, firm_id, name)
    if row is None:
        raise LookupError("Parameter not found")

    value: str | None
    if row.param_type == PARAM_SECURE_STRING:
        if not with_decryption:
            value = None
        else:
            if not (row.ciphertext and row.wrapped_dek and row.nonce):
                raise RuntimeError("SECURE_STRING missing ciphertext")
            value = crypto.decrypt(
                firm_id=firm_id,
                ciphertext=row.ciphertext,
                wrapped_dek=row.wrapped_dek,
                nonce=row.nonce,
            ).decode("utf-8")
    else:
        value = row.value_text

    record_audit(
        db,
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action="parameter.get",
        resource_type="parameter",
        resource_id=row.id,
        detail={"name": name, "with_decryption": with_decryption},
    )
    db.commit()
    return row, value


def list_parameters(
    db: Session,
    *,
    firm_id: str,
    path: str | None,
    recursive: bool,
) -> list[Parameter]:
    if not path:
        return list(db.scalars(firm_query(Parameter, firm_id)).all())

    if not path.startswith("/"):
        path = "/" + path
    path = path.rstrip("/") or "/"
    prefix = path if path.endswith("/") else path + "/"

    if recursive:
        stmt = firm_query(Parameter, firm_id).where(
            or_(Parameter.name == path, Parameter.name.startswith(prefix))
        )
        return list(db.scalars(stmt).all())

    # Non-recursive: only immediate children under path
    rows = list(
        db.scalars(firm_query(Parameter, firm_id).where(Parameter.name.startswith(prefix))).all()
    )
    child_depth = prefix.count("/")
    return [r for r in rows if r.name.count("/") == child_depth]


def delete_parameter(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    name: str,
) -> None:
    row = _get(db, firm_id, name)
    if row is None:
        raise LookupError("Parameter not found")
    rid = row.id
    db.delete(row)
    record_audit(
        db,
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action="parameter.delete",
        resource_type="parameter",
        resource_id=rid,
        detail={"name": name},
    )
    db.commit()


def parameter_to_out(row: Parameter, value: str | None = None, include_value: bool = False) -> dict:
    from sm.parameters.schemas import ParameterOut

    return ParameterOut(
        id=row.id,
        firm_id=row.firm_id,
        name=row.name,
        type=row.param_type,
        description=row.description,
        version=row.version,
        value=value if include_value else None,
        created_at=row.created_at,
        updated_at=row.updated_at,
    ).model_dump(mode="json")
