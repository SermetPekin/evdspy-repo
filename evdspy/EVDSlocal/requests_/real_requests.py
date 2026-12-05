
# ------------------------------------------------------------------------------
import inspect
import logging
import time
from typing import Optional

import requests

from evdspy.EVDSlocal.utils.utils_general import *
from evdspy.EVDSlocal.requests_.my_cache import MyCache
from evdspy.EVDSlocal.messages.error_classes import *
from evdspy.EVDSlocal.config.apikey_class import *
from evdspy.EVDSlocal.config.config import config
from evdspy.EVDSlocal.stats.save_stats_of_requests import *
from evdspy.EVDSlocal.requests_.mock_req import *

# ------------------------------------------------------------------------------
logger = logging.getLogger("evdspy.http")

DEFAULT_TIMEOUT: float = 30.0
DEFAULT_RETRIES: int = 3
DEFAULT_BACKOFF_FACTOR: float = 0.3
RETRYABLE_STATUS_CODES = frozenset({429, 502, 503, 504})

_ORIGINAL_REQUESTS_GET = requests.get
_DEFAULT_SESSION: Optional[requests.Session] = None

m_cache = MyCache()
CANCEL_REQUEST_TEMP = config.cancel_request_temp


def get_default_session() -> requests.Session:
    """Return a lazily initialized shared requests.Session for connection pooling."""
    global _DEFAULT_SESSION
    if _DEFAULT_SESSION is None:
        _DEFAULT_SESSION = requests.Session()
    return _DEFAULT_SESSION


def _supports_kwarg(func, kwarg: str) -> bool:
    try:
        sig = inspect.signature(func)
    except (TypeError, ValueError):
        return True
    for param in sig.parameters.values():
        if param.kind == inspect.Parameter.VAR_KEYWORD or param.name == kwarg:
            return True
    return False


def _retry_delay(attempt: int, backoff_factor: float, response: Optional[requests.Response] = None) -> float:
    if response is not None:
        retry_after = response.headers.get("Retry-After")
        if retry_after is not None:
            try:
                return min(float(retry_after), 30.0)
            except ValueError:
                pass
    return backoff_factor * (2 ** attempt)


class RealRequest(object):
    """HTTP GET helper with session pooling, timeout, and retry backoff."""

    def __init__(
        self,
        url: str,
        proxies=None,
        api_key=False,
        timeout: Optional[float] = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
        session: Optional[requests.Session] = None,
    ):
        self.url = url
        self.proxies = proxies
        self.timeout = DEFAULT_TIMEOUT if timeout is None else timeout
        self.retries = max(0, int(retries))
        self.backoff_factor = max(0.0, float(backoff_factor))
        self.session = session
        if not api_key:
            self.api_key = ApikeyClass().key
        else:
            self.api_key = api_key

    def _single_get(self, headers: Optional[dict] = None) -> requests.Response:
        kwargs = {}
        if headers is not None:
            kwargs["headers"] = headers
        if self.proxies is not None:
            kwargs["proxies"] = self.proxies

        # Use explicit session when given, or shared session for unpatched requests.get.
        # If a test monkeypatched requests.get, honor the mock seamlessly.
        if self.session is not None:
            kwargs["timeout"] = self.timeout
            return self.session.get(self.url, **kwargs)

        if requests.get is _ORIGINAL_REQUESTS_GET:
            kwargs["timeout"] = self.timeout
            return get_default_session().get(self.url, **kwargs)

        if _supports_kwarg(requests.get, "timeout"):
            kwargs["timeout"] = self.timeout
        return requests.get(self.url, **kwargs)

    def _request_with_retry(self, headers: Optional[dict] = None) -> requests.Response:
        last_exc: Optional[Exception] = None
        for attempt in range(self.retries + 1):
            try:
                response = self._single_get(headers=headers)
            except (requests.ConnectionError, requests.Timeout) as exc:
                last_exc = exc
                if attempt >= self.retries:
                    raise
                delay = _retry_delay(attempt, self.backoff_factor)
                logger.warning(
                    "EVDS request error (%s); retrying in %.2fs (attempt %d/%d)",
                    exc,
                    delay,
                    attempt + 1,
                    self.retries,
                )
                if delay > 0:
                    time.sleep(delay)
                continue

            if (
                isinstance(response, requests.Response)
                and response.status_code in RETRYABLE_STATUS_CODES
                and attempt < self.retries
            ):
                delay = _retry_delay(attempt, self.backoff_factor, response=response)
                logger.warning(
                    "EVDS returned HTTP %s; retrying in %.2fs (attempt %d/%d)",
                    response.status_code,
                    delay,
                    attempt + 1,
                    self.retries,
                )
                if delay > 0:
                    time.sleep(delay)
                continue

            return response

        assert last_exc is not None
        raise last_exc

    def request_no_proxy(self) -> requests.Response:
        return self._request_with_retry(headers=None)

    def request_proxy(self) -> requests.Response:
        return self._request_with_retry(headers=None)

    def request(self) -> requests.Response:
        if config.current_mode_is_test and not config.temp_cancel_mock_request:
            """ pytest will get this mock response object"""
            return mock_request(self.url, self.proxies)
        if self.proxies is None:
            return self.request_no_proxy()
        return self.request_proxy()


class RealRequestWithParam(RealRequest):
    def get_header(self) -> dict:
        return {"key": self.api_key}

    def request_no_proxy(self) -> requests.Response:
        return self._request_with_retry(headers=self.get_header())

    def request_proxy(self) -> requests.Response:
        return self._request_with_retry(headers=self.get_header())

    def request(self) -> requests.Response:
        if config.current_mode_is_test and not config.temp_cancel_mock_request:
            """ pytest will get this mock response object"""
            return mock_request(self.url, self.proxies)
        if self.proxies is None:
            return self.request_no_proxy()
        return self.request_proxy()
