from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from sm.db import Base

STAGE_CURRENT = "CURRENT"
STAGE_PENDING = "PENDING"
STAGE_PREVIOUS = "PREVIOUS"
VALID_STAGES = frozenset({STAGE_CURRENT, STAGE_PENDING, STAGE_PREVIOUS})


class Secret(Base):
    __tablename__ = "secrets"
    __table_args__ = (UniqueConstraint("firm_id", "name", name="uq_secrets_firm_name"),)

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    firm_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("firms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    versions: Mapped[list[SecretVersion]] = relationship(
        "SecretVersion", back_populates="secret", cascade="all, delete-orphan"
    )


class SecretVersion(Base):
    __tablename__ = "secret_versions"
    __table_args__ = (
        UniqueConstraint("secret_id", "version", name="uq_secret_versions_secret_version"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    firm_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("firms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    secret_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("secrets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Envelope encryption fields — never store plaintext
    ciphertext: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    wrapped_dek: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    secret: Mapped[Secret] = relationship("Secret", back_populates="versions")
    stages: Mapped[list[SecretStage]] = relationship(
        "SecretStage", back_populates="version", cascade="all, delete-orphan"
    )


class SecretStage(Base):
    """Staging labels: at most one version per (secret, stage) within a firm."""

    __tablename__ = "secret_stages"
    __table_args__ = (
        UniqueConstraint("secret_id", "stage", name="uq_secret_stages_secret_stage"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    firm_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("firms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    secret_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("secrets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("secret_versions.id", ondelete="CASCADE"), nullable=False
    )
    stage: Mapped[str] = mapped_column(String(32), nullable=False)

    version: Mapped[SecretVersion] = relationship("SecretVersion", back_populates="stages")
