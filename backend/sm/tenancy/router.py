from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from sm.authentication.deps import AuthContext, require_admin, require_auth
from sm.db import get_db
from sm.response import api_response
from sm.tenancy.models import Firm
from sm.tenancy.schemas import FirmCreate, FirmOut

router = APIRouter(prefix="/api/v1/firms", tags=["firms"])


@router.get("/me")
def get_my_firm(
    auth: AuthContext = Depends(require_auth),
    db: Session = Depends(get_db),
):
    firm = db.get(Firm, auth.firm_id)
    if firm is None:
        return api_response(status=404, message="Firm not found", data=None)
    return api_response(
        status=200,
        message="OK",
        data=FirmOut.model_validate(firm).model_dump(mode="json"),
    )


@router.post("")
def create_firm(
    body: FirmCreate,
    auth: AuthContext = Depends(require_admin),
    db: Session = Depends(get_db),
):
    existing = db.query(Firm).filter(Firm.slug == body.slug).one_or_none()
    if existing is not None:
        return api_response(status=409, message="Firm slug already exists", data=None)
    firm = Firm(name=body.name, slug=body.slug)
    db.add(firm)
    db.commit()
    db.refresh(firm)
    return api_response(
        status=201,
        message="Firm created",
        data=FirmOut.model_validate(firm).model_dump(mode="json"),
    )
