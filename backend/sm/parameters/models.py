from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, LargeBinary, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from sm.db import Base

PARAM_STRING = "STRING"
PARAM_STRING_LIST = "STRING_LIST"
PARAM_SECURE_STRING = "SECURE_STRING"
VALID_PARAM_TYPES = frozenset({PARAM_STRING, PARAM_STRING_LIST, PARAM_SECURE_STRING})


class Parameter(Base):
    __tablename__ = "parameters"
    __table_args__ = (UniqueConstraint("firm_id", "name", name="uq_parameters_firm_name"),)

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    firm_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("firms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    # Hierarchical path, e.g. /prod/api/db-host
    name: Mapped[str] = mapped_column(String(2048), nullable=False)
    param_type: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Plaintext for STRING / STRING_LIST; null for SECURE_STRING
    value_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Envelope fields for SECURE_STRING
    ciphertext: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    wrapped_dek: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    nonce: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    version: Mapped[int] = mapped_column(nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
