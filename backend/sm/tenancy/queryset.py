"""Always filter business rows by firm_id (Prosbro tenant_queryset idea)."""

from __future__ import annotations

from typing import TypeVar

from sqlalchemy import Select, select
from sqlalchemy.orm import DeclarativeBase

T = TypeVar("T", bound=DeclarativeBase)


def firm_query(model: type[T], firm_id: str) -> Select[tuple[T]]:
    if not hasattr(model, "firm_id"):
        raise TypeError(f"{model.__name__} is not firm-scoped")
    return select(model).where(model.firm_id == firm_id)  # type: ignore[attr-defined]
