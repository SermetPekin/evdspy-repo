"""Stateful EvdsClient with shared requests.Session and default configuration."""

from typing import Any, Optional, Union

import pandas as pd
import requests

from evdspy.EVDSlocal.index_requests.catalog import (
    get_categories as _get_categories,
    get_datagroups as _get_datagroups,
    search_datagroups as _search_datagroups,
    search_series as _search_series,
)
from evdspy.EVDSlocal.index_requests.get_series_indexes import get_series as _get_series
from evdspy.EVDSlocal.index_requests.get_series_indexes_exp import (
    Result,
    get_metadata as _get_metadata,
    get_series_exp as _get_series_exp,
)
from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import DateLike
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig
from evdspy.EVDSlocal.requests_.json_cache import CacheTTL
from evdspy.EVDSlocal.requests_.real_requests import (
    DEFAULT_BACKOFF_FACTOR,
    DEFAULT_RETRIES,
    DEFAULT_TIMEOUT,
)


class EvdsClient:
    """Reusable EVDS API client sharing configuration and an HTTP session.

    Supports use as a context manager::

        with EvdsClient(api_key="...", cache=True, timeout=20) as client:
            df = client.get_series("TP.DK.USD.A.YTL", start_date="2024-01-01")
            meta = client.get_metadata("TP.DK.USD.A.YTL")
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        proxy: Optional[str] = None,
        proxies: Optional[dict[str, str]] = None,
        no_proxy: bool = False,
        cache: bool = False,
        cache_ttl: CacheTTL = "daily",
        timeout: float = DEFAULT_TIMEOUT,
        retries: int = DEFAULT_RETRIES,
        backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
        paginate: bool = True,
        parse_dates: bool = True,
        basic: bool = True,
        align_start_date: bool = False,
        session: Optional[requests.Session] = None,
    ):
        self.api_key = api_key
        self.proxy = proxy
        self.proxies = proxies
        self.no_proxy = no_proxy
        self.cache = cache
        self.cache_ttl = cache_ttl
        self.timeout = timeout
        self.retries = retries
        self.backoff_factor = backoff_factor
        self.paginate = paginate
        self.parse_dates = parse_dates
        self.basic = basic
        self.align_start_date = align_start_date
        self._owns_session = session is None
        self.session: requests.Session = session if session is not None else requests.Session()

    def close(self) -> None:
        if self._owns_session and self.session is not None:
            self.session.close()

    def __enter__(self) -> "EvdsClient":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def _transport_defaults(self, overrides: dict[str, Any]) -> dict[str, Any]:
        defaults = {
            "api_key": self.api_key,
            "proxy": self.proxy,
            "proxies": self.proxies,
            "no_proxy": self.no_proxy,
            "cache": self.cache,
            "cache_ttl": self.cache_ttl,
            "timeout": self.timeout,
            "retries": self.retries,
            "backoff_factor": self.backoff_factor,
            "session": self.session,
        }
        defaults.update(overrides)
        return defaults

    def get_series(
        self,
        index: Union[str, tuple[Any, ...], list[Any]],
        start_date: Optional[DateLike] = None,
        end_date: Optional[DateLike] = None,
        frequency: Any = None,
        formulas: Any = None,
        aggregation: Any = None,
        **kwargs: Any,
    ) -> Union[pd.DataFrame, RequestConfig]:
        params = self._transport_defaults(kwargs)
        params.setdefault("basic", self.basic)
        params.setdefault("paginate", self.paginate)
        params.setdefault("parse_dates", self.parse_dates)
        params.setdefault("align_start_date", self.align_start_date)
        return _get_series(
            index=index,
            start_date=start_date,
            end_date=end_date,
            frequency=frequency,
            formulas=formulas,
            aggregation=aggregation,
            **params,
        )

    def get_series_exp(
        self,
        index: Union[str, tuple[Any, ...], list[Any]],
        start_date: Optional[DateLike] = None,
        end_date: Optional[DateLike] = None,
        frequency: Any = None,
        formulas: Any = None,
        aggregation: Any = None,
        **kwargs: Any,
    ) -> Result:
        params = self._transport_defaults(kwargs)
        params.setdefault("meta_cache", self.cache)
        params.setdefault("basic", self.basic)
        params.setdefault("paginate", self.paginate)
        params.setdefault("parse_dates", self.parse_dates)
        params.setdefault("align_start_date", self.align_start_date)
        return _get_series_exp(
            index=index,
            start_date=start_date,
            end_date=end_date,
            frequency=frequency,
            formulas=formulas,
            aggregation=aggregation,
            **params,
        )

    def get_metadata(
        self,
        codes: Union[str, tuple[str, ...], list[str]],
        **kwargs: Any,
    ) -> Union[pd.DataFrame, RequestConfig]:
        params = self._transport_defaults(kwargs)
        return _get_metadata(codes=codes, **params)

    def get_categories(self, **kwargs: Any) -> pd.DataFrame:
        params = self._transport_defaults(kwargs)
        if "cache" not in kwargs:
            params["cache"] = True
        return _get_categories(**params)

    def get_datagroups(
        self,
        category_id: Optional[Union[int, float, str]] = None,
        datagroup: Optional[str] = None,
        **kwargs: Any,
    ) -> pd.DataFrame:
        params = self._transport_defaults(kwargs)
        if "cache" not in kwargs:
            params["cache"] = True
        return _get_datagroups(
            category_id=category_id, datagroup=datagroup, **params
        )

    def search_datagroups(
        self,
        query: str,
        category_id: Optional[Union[int, str]] = None,
        **kwargs: Any,
    ) -> pd.DataFrame:
        params = self._transport_defaults(kwargs)
        if "cache" not in kwargs:
            params["cache"] = True
        return _search_datagroups(query=query, category_id=category_id, **params)

    def search_series(
        self,
        query: str,
        datagroup: Optional[str] = None,
        category_id: Optional[Union[int, str]] = None,
        max_datagroups: int = 10,
        **kwargs: Any,
    ) -> pd.DataFrame:
        params = self._transport_defaults(kwargs)
        if "cache" not in kwargs:
            params["cache"] = True
        return _search_series(
            query=query,
            datagroup=datagroup,
            category_id=category_id,
            max_datagroups=max_datagroups,
            **params,
        )


__all__ = ("EvdsClient",)
