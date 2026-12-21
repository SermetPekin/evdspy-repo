from datetime import datetime
import logging
from typing import Any, Literal, Optional, Sequence, Union

import pandas as pd
import requests

from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    DateLike,
    align_date_to_frequency_start,
    default_end_date_fnc,
    default_start_date_fnc,
    normalize_date,
    normalize_frequency,
    parse_evds_dates,
)
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig
from evdspy.EVDSlocal.messages.error_classes import EvdsEmptyDataError
from evdspy.EVDSlocal.requests_.json_cache import CacheTTL
from evdspy.EVDSlocal.requests_.real_requests import (
    DEFAULT_BACKOFF_FACTOR,
    DEFAULT_RETRIES,
    DEFAULT_TIMEOUT,
)

logger = logging.getLogger("evdspy.request")

# EVDS silently truncates long daily/weekly ranges to the latest 1,000 rows.
EVDS_PAGE_LIMIT = 1000
MAX_PAGINATION_PAGES = 100


def _extract_date_index(df: pd.DataFrame) -> Optional[pd.DatetimeIndex]:
    if not isinstance(df, pd.DataFrame) or df.empty:
        return None
    if "Tarih" in df.columns:
        return parse_evds_dates(df["Tarih"], name="Tarih")
    if df.index.name == "Tarih" or isinstance(df.index, pd.DatetimeIndex):
        return parse_evds_dates(df.index, name="Tarih")
    return None


def _earliest_timestamp(df: pd.DataFrame) -> Optional[pd.Timestamp]:
    dates = _extract_date_index(df)
    if dates is None or len(dates) == 0:
        return None
    valid = dates.dropna()
    if len(valid) == 0:
        return None
    return valid.min()


def _combine_pages(pages: Sequence[pd.DataFrame], basic: bool) -> pd.DataFrame:
    ordered = list(reversed(pages))
    if basic:
        combined = pd.concat(ordered, ignore_index=True)
        if "Tarih" in combined.columns:
            sort_keys = parse_evds_dates(combined["Tarih"], name="_evds_sort_key")
            combined = combined.assign(_evds_sort_key=sort_keys)
            combined = combined.sort_values("_evds_sort_key", kind="mergesort")
            combined = combined.drop_duplicates(subset=["_evds_sort_key"], keep="last")
            combined = combined.drop(columns=["_evds_sort_key"]).reset_index(drop=True)
        return combined

    combined = pd.concat(ordered, ignore_index=False)
    sort_keys = parse_evds_dates(combined.index, name="_evds_sort_key")
    if not sort_keys.isna().all():
        order = sort_keys.argsort(kind="mergesort")
        combined = combined.iloc[order]
        dedup_keys = sort_keys[order]
        combined = combined.loc[~dedup_keys.duplicated(keep="last")]
    return combined


def get_series(
    index: Union[str, tuple[Any, ...], list[Any]],
    start_date: Optional[DateLike] = None,
    end_date: Optional[DateLike] = None,
    frequency: Union[
        Literal[
            "daily",
            "monthly",
            "quarterly",
            "weekly",
            "annually",
            "semimonthly",
            "semiannually",
            "business",
            None,
        ],
        int,
        str,
    ] = None,
    formulas: Union[
        Literal["level", "percentage_change", "difference"],
        str,
        int,
        tuple[Any, ...],
        list[Any],
        None,
    ] = None,
    aggregation: Union[
        Literal["avg", "min", "max", "first", "last", "sum", None],
        str,
        tuple[Any, ...],
        list[Any],
        None,
    ] = None,
    cache: bool = False,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    debug: bool = False,
    api_key: Optional[str] = None,
    basic: bool = True,
    paginate: bool = True,
    parse_dates: bool = True,
    align_start_date: bool = False,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> Union[pd.DataFrame, RequestConfig]:
    """Retrieve economic data series from the CBRT EVDS API as a pandas DataFrame.

    Parameters
    ----------
    index : str or sequence of str
        Series code(s), multi-line template string, or datagroup code (``bie_...``).
    start_date : str, datetime.date, datetime.datetime, or pd.Timestamp, optional
        Start date in ``'DD-MM-YYYY'`` or ISO ``'YYYY-MM-DD'`` format, or a date object.
        Defaults to ``default_start_date_fnc()``.
    end_date : str, datetime.date, datetime.datetime, or pd.Timestamp, optional
        End date in ``'DD-MM-YYYY'`` or ISO ``'YYYY-MM-DD'`` format, or a date object.
        Defaults to ``default_end_date_fnc()``.
    frequency : str or int, optional
        Frequency name, alias (e.g. ``'yearly'``, ``'quarter'``, ``'month'``), or EVDS code 1-8.
    formulas : str, int, or tuple, optional
        Formula(s) applied per series.
    aggregation : str or tuple, optional
        Aggregation method(s) applied per series: ``avg``, ``min``, ``max``, ``first``, ``last``, ``sum``.
    cache : bool, default False
        If True, cache HTTP responses on disk.
    proxy / proxies / no_proxy : optional
        Proxy configuration.
    debug : bool, default False
        If True, perform a dry run and return ``RequestConfig`` without making an HTTP request.
    api_key : str, optional
        EVDS API key. Resolved lazily at request time from ``api_key``, ``EVDS_API_KEY``
        environment variable, or saved key.
    basic : bool, default True
        If True, return ``'Tarih'`` as a regular column; if False, keep ``'Tarih'`` as the index.
    paginate : bool, default True
        If True, automatically page backwards past EVDS's 1,000-row response limit so long
        daily/weekly ranges do not silently lose history.
    parse_dates : bool, default True
        If True, parse ``'Tarih'`` into clean period-start ``pd.Timestamp`` values across all
        frequencies and aggregations. If False, keep the raw EVDS date labels in ``'Tarih'``.

    Raises
    ------
    ValueError
        If ``frequency`` or ``start_date``/``end_date`` is invalid.
    EvdsAuthError
        If the API key is missing or rejected (HTTP 401/403).
    EvdsEmptyDataError
        If EVDS returns no observations for the requested series/date range.
    EvdsRequestError
        If the HTTP/network request fails or returns malformed JSON.
    """
    resolved_start = normalize_date(
        default_start_date_fnc() if start_date is None else start_date
    )
    resolved_end = normalize_date(
        default_end_date_fnc() if end_date is None else end_date
    )
    if datetime.strptime(resolved_start, "%d-%m-%Y") > datetime.strptime(
        resolved_end, "%d-%m-%Y"
    ):
        raise ValueError("start_date must be on or before end_date.")

    canonical_freq = normalize_frequency(frequency)
    aligned_start = align_date_to_frequency_start(resolved_start, canonical_freq)
    if aligned_start != resolved_start:
        if align_start_date:
            resolved_start = aligned_start
        else:
            logger.warning(
                "start_date=%s is not the first day of a %s period (expected %s); "
                "EVDS3 silently drops partial leading periods. Pass align_start_date=True to snap automatically.",
                resolved_start,
                canonical_freq,
                aligned_start,
            )

    first_page = get_series_internal(
        index=index,
        start_date=resolved_start,
        end_date=resolved_end,
        frequency=frequency,
        formulas=formulas,
        aggregation=aggregation,
        cache=cache,
        proxy=proxy,
        proxies=proxies,
        no_proxy=no_proxy,
        debug=debug,
        api_key=api_key,
        basic=basic,
        parse_dates=parse_dates,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )

    if debug or not paginate or not isinstance(first_page, pd.DataFrame):
        return first_page

    start_ts = pd.Timestamp(datetime.strptime(resolved_start, "%d-%m-%Y"))
    pages = [first_page]
    current_page = first_page
    prev_earliest: Optional[pd.Timestamp] = None

    for _ in range(MAX_PAGINATION_PAGES - 1):
        if len(current_page) < EVDS_PAGE_LIMIT:
            break

        earliest_ts = _earliest_timestamp(current_page)
        if earliest_ts is None or pd.isna(earliest_ts):
            break
        if earliest_ts <= start_ts:
            break
        if prev_earliest is not None and earliest_ts >= prev_earliest:
            break
        prev_earliest = earliest_ts

        window_end_ts = earliest_ts - pd.Timedelta(days=1)
        if window_end_ts < start_ts:
            break
        window_end_str = window_end_ts.strftime("%d-%m-%Y")

        try:
            next_page = get_series_internal(
                index=index,
                start_date=resolved_start,
                end_date=window_end_str,
                frequency=frequency,
                formulas=formulas,
                aggregation=aggregation,
                cache=cache,
                proxy=proxy,
                proxies=proxies,
                no_proxy=no_proxy,
                debug=False,
                api_key=api_key,
                basic=basic,
                parse_dates=parse_dates,
                timeout=timeout,
                retries=retries,
                backoff_factor=backoff_factor,
                cache_ttl=cache_ttl,
                session=session,
            )
        except EvdsEmptyDataError:
            break

        if not isinstance(next_page, pd.DataFrame) or next_page.empty:
            break

        next_earliest = _earliest_timestamp(next_page)
        if next_earliest is not None and next_earliest >= earliest_ts:
            break

        pages.append(next_page)
        current_page = next_page

    if len(pages) == 1:
        return pages[0]

    return _combine_pages(pages, basic=basic)


def get_series_internal(
    index: Union[str, tuple[Any, ...], list[Any]],
    start_date: Optional[DateLike] = None,
    end_date: Optional[DateLike] = None,
    frequency: Union[
        Literal[
            "daily",
            "monthly",
            "quarterly",
            "weekly",
            "annually",
            "semimonthly",
            "semiannually",
            "business",
            None,
        ],
        int,
        str,
    ] = None,
    formulas: Union[
        Literal["level", "percentage_change", "difference"],
        str,
        int,
        tuple[Any, ...],
        list[Any],
        None,
    ] = None,
    aggregation: Union[
        Literal["avg", "min", "max", "first", "last", "sum", None],
        str,
        tuple[Any, ...],
        list[Any],
        None,
    ] = None,
    cache: bool = False,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    debug: bool = False,
    api_key: Optional[str] = None,
    basic: bool = True,
    parse_dates: bool = True,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> Union[pd.DataFrame, RequestConfig]:
    """Execute a single EVDS series request without pagination."""
    from evdspy.EVDSlocal.index_requests.user_requests import (
        RequestConfig,
        ProxyManager,
        UrlBuilder,
        DataProcessor,
    )
    from evdspy.EVDSlocal.index_requests.user_requests.Api_requester import ApiRequester

    # ............RequestConfig................................
    config = RequestConfig(
        index=index,
        start_date=start_date,
        end_date=end_date,
        frequency=frequency,
        formulas=formulas,
        aggregation=aggregation,
        cache=cache,
    )
    # ............ProxyManager................................
    proxy_manager = ProxyManager(proxy=proxy, proxies=proxies, no_proxy=no_proxy)
    # ............UrlBuilder..................................
    url_builder = UrlBuilder(config, url_type=None)
    # ............ApiRequester................................
    api_requester = ApiRequester(
        url_builder,
        proxy_manager,
        api_key=api_key,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        session=session,
        cache_ttl=cache_ttl,
    )

    if debug:
        return api_requester.dry_request()
    # ............DataProcessor................................
    data_processor = DataProcessor(
        api_requester(), config=config, parse_dates=parse_dates
    )
    df = data_processor()
    if basic:
        df = convert(df)
    return df


def convert(df: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(df, pd.DataFrame):
        return df
    if df.index.name is not None:
        df = df.reset_index()
    if "Tarih_string" in df.columns:
        df = df.drop(columns=["Tarih_string"])
    return df


__all__ = ("get_series",)

