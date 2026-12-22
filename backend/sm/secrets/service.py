from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from sm.audit.service import record_audit
from sm.crypto.envelope import EnvelopeCrypto
from sm.secrets.models import (
    STAGE_CURRENT,
    STAGE_PREVIOUS,
    Secret,
    SecretStage,
    SecretVersion,
)
from sm.tenancy.queryset import firm_query


def _stages_map(secret: Secret) -> dict[str, int]:
    version_by_id = {v.id: v.version for v in secret.versions}
    out: dict[str, int] = {}
    for st in _flatten_stages(secret):
        ver = version_by_id.get(st.version_id)
        if ver is not None:
            out[st.stage] = ver
    return out


def _flatten_stages(secret: Secret) -> list[SecretStage]:
    stages: list[SecretStage] = []
    for v in secret.versions:
        stages.extend(v.stages)
    return stages


def _load_secret(db: Session, firm_id: str, name: str) -> Secret | None:
    stmt = (
        firm_query(Secret, firm_id)
        .where(Secret.name == name)
        .options(
            selectinload(Secret.versions).selectinload(SecretVersion.stages),
        )
    )
    return db.scalars(stmt).one_or_none()


def create_secret(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    name: str,
    description: str | None,
    secret_string: str,
    crypto: EnvelopeCrypto,
) -> Secret:
    if _load_secret(db, firm_id, name) is not None:
        raise ValueError("Secret already exists")
    payload = crypto.encrypt(firm_id=firm_id, plaintext=secret_string.encode("utf-8"))
    secret = Secret(firm_id=firm_id, name=name, description=description)
    db.add(secret)
    db.flush()
    version = SecretVersion(
        firm_id=firm_id,
        secret_id=secret.id,
        version=1,
        ciphertext=payload.ciphertext,
        wrapped_dek=payload.wrapped_dek,
        nonce=payload.nonce,
    )
    db.add(version)
    db.flush()
    db.add(
        SecretStage(
            firm_id=firm_id,
            secret_id=secret.id,
            version_id=version.id,
            stage=STAGE_CURRENT,
        )
    )
    record_audit(
        db,
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action="secret.create",
        resource_type="secret",
        resource_id=secret.id,
        detail={"name": name, "version": 1},
    )
    db.commit()
    return _load_secret(db, firm_id, name)  # type: ignore[return-value]


def put_secret_value(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    name: str,
    secret_string: str,
    promote_to_current: bool,
    crypto: EnvelopeCrypto,
) -> Secret:
    secret = _load_secret(db, firm_id, name)
    if secret is None:
        raise LookupError("Secret not found")
    next_version = max((v.version for v in secret.versions), default=0) + 1
    payload = crypto.encrypt(firm_id=firm_id, plaintext=secret_string.encode("utf-8"))
    version = SecretVersion(
        firm_id=firm_id,
        secret_id=secret.id,
        version=next_version,
        ciphertext=payload.ciphertext,
        wrapped_dek=payload.wrapped_dek,
        nonce=payload.nonce,
    )
    db.add(version)
    db.flush()

    if promote_to_current:
        current = (
            db.scalars(
                select(SecretStage).where(
                    SecretStage.secret_id == secret.id,
                    SecretStage.stage == STAGE_CURRENT,
                    SecretStage.firm_id == firm_id,
                )
            ).one_or_none()
        )
        if current is not None:
            # Move old CURRENT → PREVIOUS (replace existing PREVIOUS if any)
            prev = (
                db.scalars(
                    select(SecretStage).where(
                        SecretStage.secret_id == secret.id,
                        SecretStage.stage == STAGE_PREVIOUS,
                        SecretStage.firm_id == firm_id,
                    )
                ).one_or_none()
            )
            if prev is not None:
                db.delete(prev)
                db.flush()
            current.stage = STAGE_PREVIOUS
        db.add(
            SecretStage(
                firm_id=firm_id,
                secret_id=secret.id,
                version_id=version.id,
                stage=STAGE_CURRENT,
            )
        )
    else:
        # New version as PENDING
        pending = (
            db.scalars(
                select(SecretStage).where(
                    SecretStage.secret_id == secret.id,
                    SecretStage.stage == "PENDING",
                    SecretStage.firm_id == firm_id,
                )
            ).one_or_none()
        )
        if pending is not None:
            pending.version_id = version.id
        else:
            db.add(
                SecretStage(
                    firm_id=firm_id,
                    secret_id=secret.id,
                    version_id=version.id,
                    stage="PENDING",
                )
            )

    secret.updated_at = datetime.now(timezone.utc)
    record_audit(
        db,
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action="secret.put_value",
        resource_type="secret",
        resource_id=secret.id,
        detail={"name": name, "version": next_version},
    )
    db.commit()
    return _load_secret(db, firm_id, name)  # type: ignore[return-value]


def get_secret_value(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    name: str,
    version: int | None,
    stage: str | None,
    crypto: EnvelopeCrypto,
) -> tuple[Secret, SecretVersion, str | None]:
    secret = _load_secret(db, firm_id, name)
    if secret is None:
        raise LookupError("Secret not found")

    resolved_stage: str | None = stage
    target: SecretVersion | None = None
    if version is not None:
        target = next((v for v in secret.versions if v.version == version), None)
    elif stage is not None:
        for st in _flatten_stages(secret):
            if st.stage == stage:
                target = next((v for v in secret.versions if v.id == st.version_id), None)
                break
    else:
        for st in _flatten_stages(secret):
            if st.stage == STAGE_CURRENT:
                target = next((v for v in secret.versions if v.id == st.version_id), None)
                resolved_stage = STAGE_CURRENT
                break

    if target is None:
        raise LookupError("Secret version not found")

    record_audit(
        db,
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action="secret.get_value",
        resource_type="secret",
        resource_id=secret.id,
        detail={"name": name, "version": target.version},
    )
    db.commit()
    return secret, target, resolved_stage


def list_secrets(db: Session, *, firm_id: str) -> list[Secret]:
    stmt = firm_query(Secret, firm_id).options(
        selectinload(Secret.versions).selectinload(SecretVersion.stages),
    )
    return list(db.scalars(stmt).all())


def delete_secret(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    name: str,
) -> None:
    secret = _load_secret(db, firm_id, name)
    if secret is None:
        raise LookupError("Secret not found")
    secret_id = secret.id
    db.delete(secret)
    record_audit(
        db,
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action="secret.delete",
        resource_type="secret",
        resource_id=secret_id,
        detail={"name": name},
    )
    db.commit()


def secret_to_out(secret: Secret) -> dict:
    from sm.secrets.schemas import SecretOut

    return SecretOut(
        id=secret.id,
        firm_id=secret.firm_id,
        name=secret.name,
        description=secret.description,
        created_at=secret.created_at,
        updated_at=secret.updated_at,
        stages=_stages_map(secret),
    ).model_dump(mode="json")
