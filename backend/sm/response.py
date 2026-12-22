"""Prosbro-style API response envelope: {status, message, data}."""

from typing import Any

from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field


class ApiEnvelope(BaseModel):
    status: int
    message: str
    data: Any = None


def api_response(
    *,
    status: int,
    message: str,
    data: Any = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content={"status": status, "message": message, "data": data},
    )


class ErrorBody(BaseModel):
    status: int
    message: str
    data: dict[str, Any] | None = Field(default=None)
