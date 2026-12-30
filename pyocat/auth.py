"""Authenticated sync transport with no automatic command replay."""

from collections.abc import Mapping
from time import monotonic

from httpx2 import Client, RequestError, Response, TimeoutException

from ._http import (
    DEFAULT_LIMIT,
    check_headers,
    check_settings,
    checked_response,
    request_timeout,
)
from .exceptions import (
    WTCApiRequestError,
    WTCApiResponseTooLargeError,
    WTCApiTimeoutError,
)


class Auth:
    """Use a caller-owned session. Timeouts are in seconds, sizes in bytes."""

    def __init__(
        self,
        client: Client,
        api_key: str,
        host: str = "https://appapi.watercryst.com",
        *,
        timeout: float = 20.0,
        max_response_bytes: int = DEFAULT_LIMIT,
    ) -> None:
        check_settings(timeout, max_response_bytes)
        self.client = client
        self.api_key = api_key
        self.host = host.rstrip("/")
        self.timeout = timeout
        self.max_response_bytes = max_response_bytes

    def get(
        self, path: str, params: Mapping[str, str | int | float | bool] | None = None
    ) -> Response:
        """One GET, without redirects, with bounded uncompressed response."""
        try:
            deadline = monotonic() + self.timeout
            with self.client.stream(
                "GET",
                f"{self.host}/{path}",
                params=params,
                headers={
                    "X-API-KEY": self.api_key,
                    "Accept": "application/json",
                    "Accept-Encoding": "identity",
                },
                timeout=request_timeout(self.client.timeout, self.timeout),
                follow_redirects=False,
            ) as response:
                check_headers(response, self.max_response_bytes)
                body = bytearray()
                for chunk in response.iter_bytes():
                    if len(body) + len(chunk) > self.max_response_bytes:
                        raise WTCApiResponseTooLargeError(
                            status_code=response.status_code
                        )
                    body.extend(chunk)
                    if monotonic() > deadline:
                        raise TimeoutError
                if monotonic() > deadline:
                    raise TimeoutError
                return checked_response(response, body)
        except (TimeoutException, TimeoutError):
            raise WTCApiTimeoutError("Request timed out") from None
        except (RequestError, OSError):
            raise WTCApiRequestError("Request failed") from None
