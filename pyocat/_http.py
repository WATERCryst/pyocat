"""Common response policies for synchronous and asynchronous clients."""

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from math import isfinite

from httpx2 import Response, Timeout

from .exceptions import (
    WTCApiBadRequestError,
    WTCApiDisabledError,
    WTCApiQuotaExceededError,
    WTCApiRequestError,
    WTCApiResponseTooLargeError,
    WTCApiServerError,
    WTCApiUnauthorizedError,
    WTCApiValidationError,
)

DEFAULT_LIMIT = 512 * 1024


def check_settings(timeout: float, limit: int) -> None:
    if (
        isinstance(timeout, bool)
        or not isfinite(timeout)
        or timeout <= 0
        or type(limit) is not int
        or limit < 1
    ):
        raise ValueError("Expected positive timeout and response limit")


def _retry_after(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        seconds = float(value)
        return seconds if isfinite(seconds) and seconds >= 0 else None
    except ValueError:
        try:
            dt = parsedate_to_datetime(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=UTC)
            return max(0.0, (dt - datetime.now(UTC)).total_seconds())
        except (ValueError, TypeError, OverflowError):
            return None


def raise_for_status(response: Response) -> None:
    code = response.status_code
    if code == 200:
        return
    if code == 429:
        raise WTCApiQuotaExceededError(
            status_code=code,
            retry_after=_retry_after(response.headers.get("retry-after")),
        )
    error = {
        400: WTCApiBadRequestError,
        401: WTCApiUnauthorizedError,
        403: WTCApiDisabledError,
    }.get(code, WTCApiServerError if code >= 500 else WTCApiRequestError)
    raise error(f"HTTP {code}", status_code=code)


def check_headers(response: Response, limit: int) -> None:
    raise_for_status(response)
    if response.headers.get("content-encoding", "identity").lower() != "identity":
        raise WTCApiValidationError("Unexpected content encoding")
    try:
        size = int(response.headers.get("content-length", "0"))
        if size < 0:
            raise ValueError
    except ValueError:
        raise WTCApiValidationError("Invalid response length") from None
    if size > limit:
        raise WTCApiResponseTooLargeError(status_code=response.status_code)


def checked_response(response: Response, body: bytearray) -> Response:
    """Return a readable Response without mutating HTTPX private attributes."""
    return Response(
        response.status_code,
        headers=response.headers,
        content=bytes(body),
        request=response.request,
        extensions=response.extensions,
    )


def request_timeout(client_timeout: Timeout, limit: float) -> Timeout:
    """Preserve any shorter pool/connect/write/read limits set by the caller."""

    def bound(value: float | None) -> float:
        return limit if value is None else min(limit, value)

    return Timeout(
        connect=bound(client_timeout.connect),
        read=bound(client_timeout.read),
        write=bound(client_timeout.write),
        pool=bound(client_timeout.pool),
    )
