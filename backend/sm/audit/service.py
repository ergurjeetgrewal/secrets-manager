from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from sm.audit.models import AuditLog


def record_audit(
    db: Session,
    *,
    firm_id: str,
    actor_token_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    detail: dict[str, Any] | None = None,
) -> AuditLog:
    row = AuditLog(
        firm_id=firm_id,
        actor_token_id=actor_token_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        detail=json.dumps(detail) if detail else None,
    )
    db.add(row)
    return row
