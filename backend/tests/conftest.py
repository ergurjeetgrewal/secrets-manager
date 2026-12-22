from __future__ import annotations

import base64
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

# Force test settings before app import
os.environ["SM_DEBUG"] = "true"
os.environ["SM_BOOTSTRAP_ADMIN_TOKEN"] = "test-bootstrap-token"
os.environ["SM_BOOTSTRAP_FIRM_SLUG"] = "default"
os.environ["SM_BOOTSTRAP_FIRM_NAME"] = "Default Firm"
os.environ["SM_LOCAL_KEK_BASE64"] = base64.b64encode(b"t" * 32).decode()
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["REDIS_URL"] = "redis://127.0.0.1:6379/15"

from sm import db as db_mod  # noqa: E402
from sm.authentication.models import ApiToken  # noqa: E402
from sm.authentication.tokens import ADMIN_SCOPES, generate_token, hash_token  # noqa: E402
from sm.bootstrap import ensure_bootstrap  # noqa: E402
from sm.deps import clear_kms_cache  # noqa: E402
from sm.settings import get_settings  # noqa: E402

# Import all models for metadata
import sm.audit.models  # noqa: E402, F401
import sm.parameters.models  # noqa: E402, F401
import sm.secrets.models  # noqa: E402, F401


@pytest.fixture()
def db_engine(tmp_path):
    # File-based SQLite so multiple connections (TestClient threads) share state
    db_path = tmp_path / "test.db"
    url = f"sqlite:///{db_path}"
    os.environ["DATABASE_URL"] = url
    get_settings.cache_clear()
    clear_kms_cache()
    db_mod.reset_engine(url)
    db_mod.Base.metadata.create_all(bind=db_mod.engine)
    yield db_mod.engine
    db_mod.Base.metadata.drop_all(bind=db_mod.engine)
    db_mod.engine.dispose()
    get_settings.cache_clear()
    clear_kms_cache()


@pytest.fixture()
def db(db_engine) -> Session:
    session = db_mod.SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db_engine):
    get_settings.cache_clear()
    clear_kms_cache()
    settings = get_settings()
    session = db_mod.SessionLocal()
    try:
        ensure_bootstrap(session, settings)
    finally:
        session.close()

    # Import app after engine reset
    from sm.main import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def bootstrap_token() -> str:
    return "test-bootstrap-token"


@pytest.fixture()
def auth_header(bootstrap_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {bootstrap_token}"}


@pytest.fixture()
def second_firm_token(db: Session, client, auth_header) -> str:
    """Create a second firm + admin token for isolation tests."""
    resp = client.post(
        "/api/v1/firms",
        json={"name": "Other Firm", "slug": "other"},
        headers=auth_header,
    )
    assert resp.status_code == 201, resp.text
    firm_id = resp.json()["data"]["id"]

    raw = generate_token()
    token = ApiToken(
        firm_id=firm_id,
        name="other-admin",
        token_hash=hash_token(raw),
        scopes=ADMIN_SCOPES,
        is_bootstrap=False,
    )
    db.add(token)
    db.commit()
    return raw
