"""Shared wire types. Only documented UTC fields may assume UTC."""

from datetime import UTC, datetime
from typing import Annotated

from pydantic import BeforeValidator, Field, StrictFloat, StrictInt


def _utc(value: object) -> datetime:
    if isinstance(value, str):
        if len(value) < 16 or value[10] not in "Tt ":
            raise ValueError("Expected an ISO date and time")
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        raise ValueError("Expected a timestamp")
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


UtcDateTime = Annotated[datetime, BeforeValidator(_utc)]
Number = StrictInt | Annotated[StrictFloat, Field(allow_inf_nan=False)]
NonNegative = Annotated[Number, Field(ge=0)]
