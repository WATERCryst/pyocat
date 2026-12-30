"""Endpoint-specific validation, shared by sync and async callers."""

import json
from math import isfinite

from pydantic import BaseModel, TypeAdapter

from .exceptions import WTCApiValidationError
from .models import (
    DeviceResponse,
    MeasurementResponse,
    StateResponse,
    StatisticsResponse,
)
from .models._types import NonNegative

_consumption = TypeAdapter[float](NonNegative)


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return result


def _finite_number(token: str) -> float:
    value = float(token)
    if not isfinite(value):
        raise ValueError("Non-finite number")
    return value


def parse_body(body: bytes | str) -> object:
    try:
        return json.loads(
            body,
            object_pairs_hook=_unique_fields,
            parse_float=_finite_number,
            parse_constant=_finite_number,
        )
    except (ValueError, RecursionError, OverflowError):
        raise WTCApiValidationError("Invalid JSON") from None


def consumption(body: bytes) -> float:
    try:
        return float(_consumption.validate_python(parse_body(body)))
    except (ValueError, OverflowError, TypeError):
        raise WTCApiValidationError("Invalid consumption") from None


def validate[T: BaseModel](model: type[T], payload: object) -> T:
    try:
        result = model.model_validate(payload)
        if (
            isinstance(result, DeviceResponse)
            and not (result.biocat_serial or "").strip()
        ):
            raise ValueError
        if isinstance(result, StateResponse) and result.online is None:
            raise ValueError
        if isinstance(result, MeasurementResponse) and not result.model_fields_set:
            raise ValueError
        if isinstance(result, StatisticsResponse) and (
            "entries" not in result.model_fields_set
            or any(e.date is None or e.consumption is None for e in result.entries)
        ):
            raise ValueError
        return result
    except (ValueError, OverflowError, TypeError, RecursionError):
        raise WTCApiValidationError(f"Invalid {model.__name__}") from None


def pause_minutes(minutes: int) -> int:
    if type(minutes) is not int or not 1 <= minutes <= 4320:
        raise WTCApiValidationError("Expected 1 to 4320 whole minutes")
    return minutes
