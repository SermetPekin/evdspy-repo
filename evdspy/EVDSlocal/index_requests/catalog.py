"""Modern EVDS catalog & series discovery helpers (categories, datagroups, search)."""

from dataclasses import dataclass
from typing import Any, Optional, Union

import pandas as pd
import requests

from evdspy.EVDSlocal.index_requests.user_requests.Api_requester import ApiRequester
from evdspy.EVDSlocal.index_requests.user_requests.Proxy_manager import ProxyManager
from evdspy.EVDSlocal.messages.error_classes import EvdsEmptyDataError
from evdspy.EVDSlocal.requests_.json_cache import CacheTTL
from evdspy.EVDSlocal.requests_.real_requests import (
    DEFAULT_BACKOFF_FACTOR,
    DEFAULT_RETRIES,
    DEFAULT_TIMEOUT,
)

EVDS_BASE_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis"


@dataclass
class _SimpleUrlConfig:
    cache: bool = True


class _StaticUrlBuilder:
    def __init__(self, url: str, cache: bool = True):
        self.url = url
        self.config = _SimpleUrlConfig(cache=cache)


def _fetch_catalog_json(
    url: str,
    *,
    cache: bool = True,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    api_key: Optional[str] = None,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> Any:
    proxy_manager = ProxyManager(proxy=proxy, proxies=proxies, no_proxy=no_proxy)
    url_builder = _StaticUrlBuilder(url=url, cache=cache)
    requester = ApiRequester(
        url_builder,
        proxy_manager,
        api_key=api_key,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        session=session,
        cache_ttl=cache_ttl,
    )
    return requester()


def _records_to_df(payload: Any, empty_message: str) -> pd.DataFrame:
    if isinstance(payload, dict) and "items" in payload:
        payload = payload["items"]
    if not payload or not isinstance(payload, list):
        raise EvdsEmptyDataError(empty_message)
    df = pd.DataFrame.from_records(payload)
    if df.empty:
        raise EvdsEmptyDataError(empty_message)
    return df


def _filter_df_by_query(
    df: pd.DataFrame, query: str, columns: tuple[str, ...]
) -> pd.DataFrame:
    tokens = [tok.lower() for tok in query.strip().split() if tok]
    if not tokens:
        return df.copy()
    searchable = [c for c in columns if c in df.columns]
    if not searchable:
        searchable = list(df.columns)
    combined = (
        df[searchable]
        .fillna("")
        .astype(str)
        .agg(" ".join, axis=1)
        .str.lower()
    )
    mask = pd.Series(True, index=df.index)
    for tok in tokens:
        mask = mask & combined.str.contains(tok, regex=False)
    return df.loc[mask].reset_index(drop=True)


def get_categories(
    cache: bool = True,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    api_key: Optional[str] = None,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """Return all EVDS top-level categories as a pandas DataFrame."""
    url = f"{EVDS_BASE_URL}/categories/type=json"
    payload = _fetch_catalog_json(
        url,
        cache=cache,
        proxy=proxy,
        proxies=proxies,
        no_proxy=no_proxy,
        api_key=api_key,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )
    return _records_to_df(payload, "EVDS returned no categories.")


def get_datagroups(
    category_id: Optional[Union[int, str]] = None,
    cache: bool = True,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    api_key: Optional[str] = None,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """Return EVDS datagroups as a pandas DataFrame.

    Parameters
    ----------
    category_id : int or str, optional
        If omitted, fetches all datagroups across every category (``mode=0``).
        If given, fetches datagroups belonging to that category (``mode=2``).
    """
    if category_id is None:
        url = f"{EVDS_BASE_URL}/datagroups/mode=0&type=json"
    else:
        url = f"{EVDS_BASE_URL}/datagroups/mode=2&code={category_id}&type=json"
    payload = _fetch_catalog_json(
        url,
        cache=cache,
        proxy=proxy,
        proxies=proxies,
        no_proxy=no_proxy,
        api_key=api_key,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )
    return _records_to_df(
        payload, f"EVDS returned no datagroups for category_id={category_id!r}."
    )


def search_datagroups(
    query: str,
    category_id: Optional[Union[int, str]] = None,
    cache: bool = True,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    api_key: Optional[str] = None,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """Search EVDS datagroups by keyword (case-insensitive, multi-word)."""
    df = get_datagroups(
        category_id=category_id,
        cache=cache,
        proxy=proxy,
        proxies=proxies,
        no_proxy=no_proxy,
        api_key=api_key,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )
    return _filter_df_by_query(
        df,
        query,
        columns=(
            "DATAGROUP_CODE",
            "DATAGROUP_NAME",
            "DATAGROUP_NAME_ENG",
            "NOTE",
            "NOTE_ENG",
        ),
    )


def search_series(
    query: str,
    datagroup: Optional[str] = None,
    category_id: Optional[Union[int, str]] = None,
    max_datagroups: int = 10,
    cache: bool = True,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    api_key: Optional[str] = None,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> pd.DataFrame:
    """Search EVDS series by keyword.

    Parameters
    ----------
    query : str
        Case-insensitive search keywords (all space-separated tokens must match).
    datagroup : str, optional
        If provided (e.g. ``'bie_tukfiy2025'``), searches directly inside that datagroup's series list.
        Otherwise, first finds matching datagroups via ``search_datagroups`` (up to ``max_datagroups``)
        and fetches their series lists.
    category_id : int or str, optional
        Restrict datagroup discovery to a specific EVDS category.
    max_datagroups : int, default 10
        Maximum number of matched datagroups to expand when ``datagroup`` is not specified.
    """
    common_kwargs = dict(
        cache=cache,
        proxy=proxy,
        proxies=proxies,
        no_proxy=no_proxy,
        api_key=api_key,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )

    series_cols = (
        "SERIE_CODE",
        "SERIE_NAME",
        "SERIE_NAME_ENG",
        "DATAGROUP_CODE",
        "TAG",
        "UNIT",
    )

    if datagroup is not None:
        url = f"{EVDS_BASE_URL}/serieList/type=json&code={datagroup.strip()}"
        payload = _fetch_catalog_json(url, **common_kwargs)
        df = _records_to_df(payload, f"EVDS returned no series for datagroup {datagroup!r}.")
        return _filter_df_by_query(df, query, columns=series_cols)

    matched_groups = search_datagroups(
        query, category_id=category_id, **common_kwargs
    )
    if matched_groups.empty or "DATAGROUP_CODE" not in matched_groups.columns:
        return pd.DataFrame()

    dg_codes = list(matched_groups["DATAGROUP_CODE"].dropna().unique())[: max(1, int(max_datagroups))]
    frames = []
    for dg_code in dg_codes:
        url = f"{EVDS_BASE_URL}/serieList/type=json&code={dg_code}"
        try:
            payload = _fetch_catalog_json(url, **common_kwargs)
            frames.append(_records_to_df(payload, f"No series for {dg_code}"))
        except EvdsEmptyDataError:
            continue

    if not frames:
        return pd.DataFrame()

    all_series = pd.concat(frames, axis="rows", join="outer", ignore_index=True)
    filtered = _filter_df_by_query(all_series, query, columns=series_cols)
    # If the query matched the datagroup title (e.g. "inflation expectations") but individual
    # series names use slightly different wording, return all series from the matched datagroups.
    return filtered if not filtered.empty else all_series


__all__ = (
    "get_categories",
    "get_datagroups",
    "search_datagroups",
    "search_series",
)
