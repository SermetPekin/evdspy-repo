

from abc import ABC
from typing import Optional


class EvdsError(Exception):
    """Base exception for EVDS API and data processing errors."""


class EvdsAuthError(EvdsError):
    """Raised when the EVDS API key is missing, invalid, or rejected (HTTP 401/403)."""

    def __init__(
        self,
        message: str = "EVDS API key is missing or invalid.",
        *,
        status_code: Optional[int] = None,
        url: Optional[str] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.url = url
        super().__init__(message)


class EvdsRequestError(EvdsError):
    """Raised when an HTTP/network request to EVDS fails or returns malformed data."""

    def __init__(
        self,
        message: str = "EVDS API request failed.",
        *,
        status_code: Optional[int] = None,
        url: Optional[str] = None,
        response_text: Optional[str] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.url = url
        self.response_text = response_text
        super().__init__(message)


class EvdsEmptyDataError(EvdsError):
    """Raised when EVDS returns an empty dataset for the requested codes/date range."""

    def __init__(
        self,
        message: str = "EVDS returned no data for the requested series or date range.",
        *,
        url: Optional[str] = None,
    ):
        self.message = message
        self.url = url
        super().__init__(message)


###########################  Legacy Base Exception Class ###########################
class BaseException(Exception):
    def __init__(self, message="Something happpened"):
        self.message = message
        super().__init__(self.message)

    def __str__(self):
        return f" -> {self.message}"


###########################  / Legacy Base Exception Class ###########################
class ApiKeyNotSetError(EvdsAuthError):
    def __init__(self, message="Api key not set yet."):
        super().__init__(message)


class SeriesEmptyError(BaseException):
    def __init__(self, message="Series cannot be empty"):
        self.message = message
        super().__init__(message)


class OptionsFileNotLoadedError(BaseException):
    def __init__(self, message="Options file not loaded..."):
        self.message = message
        super().__init__(message)


class SeriesFileDoesNotExists(BaseException):
    def __init__(self, message="Series file does not exist..."):
        self.message = message
        super().__init__(message)


class BucketFromSeriesFolderCreateError(BaseException):
    def __init__(self, message="BucketFromSeriesFolderCreateError folder problem"):
        self.message = message
        super().__init__(message)


class ExceptionMixing(ABC):
    ...
