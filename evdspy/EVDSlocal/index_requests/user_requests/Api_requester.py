# ...........................................................................................
import logging
import os
import requests
from typing import Any, Optional


# ...........................................................................................
from evdspy.EVDSlocal.config.apikey_class import ApikeyClass
from evdspy.EVDSlocal.index_requests.user_requests.Url_builder import UrlBuilder
from evdspy.EVDSlocal.index_requests.user_requests.Proxy_manager import ProxyManager
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig
from evdspy.EVDSlocal.messages.error_classes import EvdsAuthError, EvdsRequestError
from evdspy.EVDSlocal.requests_.json_cache import CacheTTL, get_json_cache
from evdspy.EVDSlocal.requests_.real_requests import (
    DEFAULT_BACKOFF_FACTOR,
    DEFAULT_RETRIES,
    DEFAULT_TIMEOUT,
    RealRequestWithParam,
)
from evdspy.EVDSlocal.utils.utils_test import ApiClassWhileTesting
from evdspy.EVDSlocal.utils.github_actions import PytestTesting, GithubActions

logger = logging.getLogger("evdspy.request")

# ...........................................................................................


def _resolve_api_key_lazily(explicit_api_key: Optional[str] = None, check: bool = True) -> Any:
    """Resolve the EVDS API key lazily at request time.

    Priority:
      1. Explicit ``api_key`` argument passed to the call.
      2. ``EVDS_API_KEY`` environment variable (read dynamically, not at import time).
      3. Saved/runtime key in ``ApikeyClass``.
      4. Testing fallback key file (when running under pytest/CI).
    """
    if isinstance(explicit_api_key, str) and explicit_api_key.strip():
        return explicit_api_key.strip()

    env_key = os.environ.get("EVDS_API_KEY")
    if isinstance(env_key, str) and env_key.strip():
        return env_key.strip()

    stored_key = ApikeyClass().get_stored_api_key()
    if stored_key:
        return stored_key

    if PytestTesting().is_testing() or GithubActions().is_testing():
        test_key = ApiClassWhileTesting()()
        if isinstance(test_key, str) and test_key.strip():
            return test_key.strip()

    if check:
        raise EvdsAuthError(
            "EVDS API key is not set. Pass api_key=..., set EVDS_API_KEY in the "
            "environment or .env file, or call evdspy.save('YOUR_KEY')."
        )
    return False


# ....................................................................... ApiRequester
class ApiRequester:
    def __init__(
        self,
        url_builder: UrlBuilder,
        proxy_manager: ProxyManager,
        api_key: Optional[str] = None,
        timeout: Optional[float] = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
        session: Optional[requests.Session] = None,
        cache_ttl: CacheTTL = "daily",
    ):
        self.url_builder = url_builder
        self.proxy_manager = proxy_manager
        self.proxies = self.proxy_manager.get_proxies()
        self.url = self.url_builder.url
        self.api_key = api_key
        self.timeout = DEFAULT_TIMEOUT if timeout is None else timeout
        self.retries = retries
        self.backoff_factor = backoff_factor
        self.session = session
        self.cache_ttl = cache_ttl
        self.response = None

    def get(self):
        return self.request()

    def __call__(self, *args, **kwargs):
        return self.get()

    def dry_request(self) -> RequestConfig:
        api_key = self.get_api_key(check=False)
        print(f"""
---------------------------------
    [debug mode is turned on]
        api_key = {self.obscure(api_key)}
        proxies = {self.proxies}
        url  = {self.url}
    ! request was not made because debug mode is turned on
    in order to make the request run get_series(... , debug = False )
---------------------------------
""")
        return self.url_builder.config

    def is_response_ok(self, response):
        return isinstance(response, requests.Response) and response.status_code == 200

    @staticmethod
    def obscure(string: str):
        return ApikeyClass().obscure(string)

    def get_api_key(self, check=True) -> Any:
        return _resolve_api_key_lazily(self.api_key, check=check)

    def get_api_key_while_testing(self):
        return ApiClassWhileTesting()()

    def _validate_and_parse_response(self, response: Any) -> Any:
        if not isinstance(response, requests.Response):
            raise EvdsRequestError(
                "EVDS API request did not return a valid HTTP response.",
                url=self.url,
            )

        if response.status_code in (401, 403):
            raise EvdsAuthError(
                f"EVDS API authentication failed (HTTP {response.status_code}). "
                "Verify your EVDS_API_KEY.",
                status_code=response.status_code,
                url=self.url,
            )

        if response.status_code != 200:
            snippet = (response.text or "").strip()[:300]
            msg = (
                f"EVDS API returned HTTP {response.status_code}: {snippet}"
                if snippet
                else f"EVDS API returned HTTP {response.status_code}."
            )
            raise EvdsRequestError(
                msg,
                status_code=response.status_code,
                url=self.url,
                response_text=response.text,
            )

        try:
            return response.json()
        except ValueError as exc:
            raise EvdsRequestError(
                f"EVDS API returned invalid JSON (HTTP {response.status_code}).",
                status_code=response.status_code,
                url=self.url,
                response_text=response.text,
            ) from exc

    def _fetch_with_cache(self, proxies: Any, use_cache: bool) -> Any:
        cache = get_json_cache()
        if use_cache:
            hit, cached_payload = cache.get(self.url, ttl=self.cache_ttl)
            if hit:
                return cached_payload

        api_key = self.get_api_key(check=True)
        requester = RealRequestWithParam(
            self.url,
            proxies=proxies,
            api_key=api_key,
            timeout=self.timeout,
            retries=self.retries,
            backoff_factor=self.backoff_factor,
            session=self.session,
        )
        try:
            response = requester.request()
        except requests.RequestException as exc:
            raise EvdsRequestError(
                f"EVDS API request failed: {exc}",
                url=self.url,
            ) from exc

        self.response = response
        payload = self._validate_and_parse_response(response)
        if use_cache:
            cache.set(self.url, payload)
        return payload

    def request(self) -> Any:
        proxies = self.proxy_manager.get_proxies() if self.proxy_manager is not None else None
        use_cache = bool(getattr(self.url_builder.config, "cache", False))
        return self._fetch_with_cache(proxies=proxies, use_cache=use_cache)

    def is_ok(self) -> bool:
        response = self.response
        ok = isinstance(response, requests.Response) and response.status_code == 200
        if not ok:
            self.dry_request()
            raise EvdsRequestError("EVDS API request was not successful.", url=self.url)
        logger.debug("EVDS response OK for %s", self.url)
        return ok


# ....................................................................... ApiRequesterNoProxy
class ApiRequesterNoProxy(ApiRequester):
    def __init__(
        self,
        url_builder: UrlBuilder,
        proxy_manager: Optional[ProxyManager] = None,
        api_key: Optional[str] = None,
        timeout: Optional[float] = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
        session: Optional[requests.Session] = None,
        cache_ttl: CacheTTL = "daily",
    ):
        self.url_builder = url_builder
        self.proxy_manager = None
        self.proxies = None
        self.url = self.url_builder.url
        self.api_key = api_key
        self.timeout = DEFAULT_TIMEOUT if timeout is None else timeout
        self.retries = retries
        self.backoff_factor = backoff_factor
        self.session = session
        self.cache_ttl = cache_ttl
        self.response = None

    def request(self) -> Any:
        use_cache = bool(getattr(self.url_builder.config, "cache", False))
        return self._fetch_with_cache(proxies=None, use_cache=use_cache)


