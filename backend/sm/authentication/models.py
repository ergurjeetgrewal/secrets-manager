from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from sm.db import Base


class ApiToken(Base):
    __tablename__ = "api_tokens"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    firm_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("firms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    # Comma-separated scopes: admin,secrets:read,secrets:write,params:read,params:write
    scopes: Mapped[str] = mapped_column(Text, nullable=False, default="secrets:read,secrets:write")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Marks the env-bootstrap token so we can rotate its hash on restart
    is_bootstrap: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
