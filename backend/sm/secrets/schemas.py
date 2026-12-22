from datetime import datetime

from pydantic import BaseModel, Field


class SecretCreate(BaseModel):
    name: str = Field(min_length=1, max_length=512)
    description: str | None = None
    secret_string: str = Field(min_length=1, description="Plaintext value to encrypt")


class SecretPutValue(BaseModel):
    secret_string: str = Field(min_length=1)
    # If true, new version becomes CURRENT and old CURRENT → PREVIOUS
    promote_to_current: bool = True


class SecretOut(BaseModel):
    id: str
    firm_id: str
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    stages: dict[str, int] = Field(default_factory=dict)

    model_config = {"from_attributes": True}


class SecretValueOut(BaseModel):
    name: str
    version: int
    stage: str | None = None
    secret_string: str
