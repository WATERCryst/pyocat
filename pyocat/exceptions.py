class WTCApiError(Exception):
    """Public failure metadata without response bodies or credentials."""

    def __init__(
        self,
        *args: object,
        status_code: int | None = None,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(*args)
        self.status_code = status_code
        self.retry_after = retry_after


class WTCApiCancelledError(WTCApiError):
    """Legacy import only. asyncio.CancelledError now propagates."""


class WTCApiDisabledError(WTCApiError):
    """Exception raised when accessing the disabled API"""


class WTCApiQuotaExceededError(WTCApiError):
    """Exception raised when the request quota has been exceeded"""


class WTCApiRequestError(WTCApiError):
    """Exception raised when a client-side error occurs"""


class WTCApiServerError(WTCApiError):
    """Exception raised when a server-side API failure occurs"""


class WTCApiTimeoutError(WTCApiError):
    """Exception raised when a request timeout occurs"""


class WTCApiUnauthorizedError(WTCApiError):
    """Exception raised for unauthorized access"""


class WTCApiValidationError(WTCApiError):
    """Exception raised when model validation failed"""


class WTCApiBadRequestError(WTCApiRequestError):
    """The endpoint rejected the request (HTTP 400)."""


class WTCApiResponseTooLargeError(WTCApiValidationError):
    """The received or declared body exceeds the configured limit."""
