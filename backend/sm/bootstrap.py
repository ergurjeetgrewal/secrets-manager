"""Create default firm + bootstrap admin token from env on startup."""

from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from sm.authentication.models import ApiToken
from sm.authentication.tokens import ADMIN_SCOPES, hash_token
from sm.settings import Settings
from sm.tenancy.models import Firm

logger = logging.getLogger(__name__)


def ensure_bootstrap(db: Session, settings: Settings) -> None:
    raw = settings.bootstrap_admin_token
    if not raw:
        logger.info("SM_BOOTSTRAP_ADMIN_TOKEN unset; skipping bootstrap")
        return

    firm = db.query(Firm).filter(Firm.slug == settings.bootstrap_firm_slug).one_or_none()
    if firm is None:
        firm = Firm(name=settings.bootstrap_firm_name, slug=settings.bootstrap_firm_slug)
        db.add(firm)
        db.flush()
        logger.info("Created bootstrap firm slug=%s", firm.slug)

    token_hash = hash_token(raw)
    existing = (
        db.query(ApiToken)
        .filter(ApiToken.firm_id == firm.id, ApiToken.is_bootstrap.is_(True))
        .one_or_none()
    )
    if existing is None:
        db.add(
            ApiToken(
                firm_id=firm.id,
                name="bootstrap-admin",
                token_hash=token_hash,
                scopes=ADMIN_SCOPES,
                is_bootstrap=True,
            )
        )
        logger.info("Created bootstrap admin token for firm=%s", firm.slug)
    else:
        # Keep hash in sync if env token rotated
        if existing.token_hash != token_hash:
            existing.token_hash = token_hash
            existing.revoked_at = None
            logger.info("Updated bootstrap admin token hash for firm=%s", firm.slug)

    db.commit()
