from datetime import datetime

from pydantic import BaseModel, Field


class TokenCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    scopes: str = Field(
        default="secrets:read,secrets:write,params:read,params:write",
        description="Comma-separated scopes",
    )


class TokenOut(BaseModel):
    id: str
    firm_id: str
    name: str
    scopes: str
    created_at: datetime
    revoked_at: datetime | None = None
    is_bootstrap: bool = False

    model_config = {"from_attributes": True}


class TokenCreated(TokenOut):
    token: str = Field(description="Plaintext token — shown once")
