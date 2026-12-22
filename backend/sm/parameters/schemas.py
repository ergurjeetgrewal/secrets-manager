from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

ParamType = Literal["STRING", "STRING_LIST", "SECURE_STRING"]


class ParameterPut(BaseModel):
    name: str = Field(min_length=1, max_length=2048, pattern=r"^/")
    type: ParamType = "STRING"
    value: str = Field(min_length=1)
    description: str | None = None
    overwrite: bool = False

    @model_validator(mode="after")
    def _string_list_format(self):
        if self.type == "STRING_LIST" and "," not in self.value and self.value.strip() == "":
            raise ValueError("STRING_LIST value must be a non-empty comma-separated string")
        return self


class ParameterOut(BaseModel):
    id: str
    firm_id: str
    name: str
    type: str
    description: str | None
    version: int
    value: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
