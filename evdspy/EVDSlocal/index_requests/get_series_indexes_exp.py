from dataclasses import dataclass
import re
from typing import Any, Callable, Literal, Optional, Union

import pandas as pd
import requests

from evdspy.EVDSlocal.index_requests.get_series_indexes import get_series
from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import DateLike
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig
from evdspy.EVDSlocal.requests_.json_cache import CacheTTL
from evdspy.EVDSlocal.requests_.real_requests import (
    DEFAULT_BACKOFF_FACTOR,
    DEFAULT_RETRIES,
    DEFAULT_TIMEOUT,
)


def create_metadata_url(series_code: str, response_type: str = "json") -> str:
    base_url = "https://evds3.tcmb.gov.tr/igmevdsms-dis/serieList"
    return f"{base_url}?type={response_type}&code={series_code}&mode=2"


def get_metadata_for_index(
    index: Union[str, tuple[Any, ...], list[Any]],
    proxy_manager: Any,
    cache: bool = True,
    api_key: Optional[str] = None,
    debug: bool = False,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> Union[pd.DataFrame, RequestConfig]:
    from evdspy.EVDSlocal.index_requests.user_requests import ApiRequester, DataProcessor
    from evdspy.EVDSlocal.index_requests.user_requests.Url_builder import HelpUrlBuilder

    config = RequestConfig(index, cache=cache)
    codes = tuple(c for c in config.index if isinstance(c, str) and c.strip())
    if not codes:
        raise ValueError("codes must contain at least one series or datagroup code.")

    def fetch_one(index_local: str):
        config_local = RequestConfig(index_local, cache=cache)
        help_url_builder = HelpUrlBuilder(config_local)
        api_requester = ApiRequester(
            help_url_builder,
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
        metadata_processor = DataProcessor(api_requester(), parse_dates=False)
        return metadata_processor()

    metas = tuple(map(fetch_one, codes))
    if debug:
        return config
    return pd.concat(metas, axis="rows", join="outer", ignore_index=True)


def get_metadata(
    codes: Union[str, tuple[str, ...], list[str]],
    cache: bool = False,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    api_key: Optional[str] = None,
    debug: bool = False,
    timeout: Optional[float] = DEFAULT_TIMEOUT,
    retries: int = DEFAULT_RETRIES,
    backoff_factor: float = DEFAULT_BACKOFF_FACTOR,
    cache_ttl: CacheTTL = "daily",
    session: Optional[requests.Session] = None,
) -> Union[pd.DataFrame, RequestConfig]:
    """Query EVDS series/datagroup metadata directly without downloading observations.

    Parameters
    ----------
    codes : str or sequence of str
        One series code, a tuple/list of codes, a multi-line template string,
        or a datagroup code (``bie_...``).
    cache : bool, default False
        If True, cache metadata HTTP responses on disk.
    proxy / proxies / no_proxy : optional
        Proxy configuration.
    api_key : str, optional
        EVDS API key (resolved lazily at request time if omitted).
    debug : bool, default False
        If True, print request URLs and return ``RequestConfig`` without making HTTP requests.
    timeout / retries / backoff_factor / cache_ttl / session : optional
        HTTP transport and caching options.

    Returns
    -------
    pd.DataFrame
        Metadata table with columns such as ``SERIE.CODE``, ``SERIE.NAME.ENG``,
        ``START.DATE``, ``END.DATE``, ``UNIT``, ``FREQUENCY.STR``, etc.
    """
    from evdspy.EVDSlocal.index_requests.user_requests import ProxyManager

    proxy_manager = ProxyManager(proxy=proxy, proxies=proxies, no_proxy=no_proxy)
    return get_metadata_for_index(
        codes,
        proxy_manager,
        cache=cache,
        api_key=api_key,
        debug=debug,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )


@dataclass
class Result:
    """
    get_series_exp function returns an instance of this class.
    data : pd.DataFrame
    metadata : pd.DataFrame
    write : creates an Excel file with data and metadata on two sheets
    to_excel : alias for write
    """

    data: pd.DataFrame
    metadata: pd.DataFrame
    write: Callable

    def __post_init__(self):
        self.to_excel = self.write

    def rename_columns(
        self, lang: Literal["eng", "en", "tr"] = "eng", inplace: bool = False
    ) -> pd.DataFrame:
        """Return a copy of ``self.data`` with series code columns renamed to readable labels.

        Parameters
        ----------
        lang : ``'eng'`` (or ``'en'``) or ``'tr'``, default ``'eng'``
            Choose English (``SERIE.NAME.ENG``) or Turkish (``SERIE.NAME``) labels.
        inplace : bool, default False
            If True, also replaces ``self.data`` with the renamed DataFrame.
        """
        lang_key = str(lang).strip().lower()
        if lang_key in ("eng", "en"):
            primary, fallback = "SERIE.NAME.ENG", "SERIE.NAME"
        elif lang_key == "tr":
            primary, fallback = "SERIE.NAME", "SERIE.NAME.ENG"
        else:
            raise ValueError(f"Unknown lang {lang!r}. Use 'eng' or 'tr'.")

        if not isinstance(self.data, pd.DataFrame) or not isinstance(self.metadata, pd.DataFrame):
            return self.data

        code_col = "SERIE.CODE" if "SERIE.CODE" in self.metadata.columns else "SERIE_CODE"
        if code_col not in self.metadata.columns:
            return self.data.copy()

        label_map: dict[str, str] = {}
        for _, row in self.metadata.iterrows():
            code = str(row.get(code_col, "")).strip()
            if not code:
                continue
            name = row.get(primary)
            if not isinstance(name, str) or not name.strip():
                name = row.get(fallback)
            if isinstance(name, str) and name.strip():
                label_map[code] = name.strip()

        formula_suffix_re = re.compile(r"^(.*)-([0-8])$")
        proposed: list[tuple[str, str]] = []
        for col in self.data.columns:
            col_str = str(col)
            if col_str in label_map:
                proposed.append((col_str, label_map[col_str]))
                continue
            m = formula_suffix_re.match(col_str)
            if m and m.group(1) in label_map:
                proposed.append((col_str, f"{label_map[m.group(1)]} (-{m.group(2)})"))
            else:
                proposed.append((col_str, col_str))

        # Disambiguate duplicate target labels by appending [CODE]
        counts: dict[str, int] = {}
        for _, target in proposed:
            counts[target] = counts.get(target, 0) + 1

        rename_dict = {
            orig: (f"{target} [{orig}]" if counts[target] > 1 and target != orig else target)
            for orig, target in proposed
        }
        renamed = self.data.rename(columns=rename_dict)
        if inplace:
            self.data = renamed
        return renamed

    def __str__(self):
        content = super().__str__()

        return (
            """
    ! get_series_exp function returns instance of this class 
    <Result>
    data     : pd.DataFrame  => contains data [ same as what get_series function returns ] 
    metadata : pd.DataFrame  => contains metadata if available 
    write    : Callable      => creates and Excel file with data and metadadata of two sheets 
    to_excel : Callable      =>  same with write to meet pandas to_excel function 
    
        """
            + content
        )


def get_series_exp(
    index: Union[str, tuple[Any, ...], list[Any]],
    start_date: Optional[DateLike] = None,
    end_date: Optional[DateLike] = None,
    frequency: Union[
        Literal[
            "daily",
            "monthly",
            "weekly",
            "quarterly",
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
    meta_cache: bool = False,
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
) -> Result:
    """Retrieve economic data series together with their EVDS metadata.

    Accepts the same parameters as ``get_series`` plus ``meta_cache`` and returns
    a ``Result`` object with ``.data``, ``.metadata``, ``.rename_columns()``, and ``.to_excel()``.
    """
    from evdspy.EVDSlocal.index_requests.user_requests import ProxyManager

    proxy_manager = ProxyManager(proxy=proxy, proxies=proxies, no_proxy=no_proxy)

    main_data = get_series(
        index,
        start_date=start_date,
        end_date=end_date,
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
        paginate=paginate,
        parse_dates=parse_dates,
        align_start_date=align_start_date,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )

    metadata_ = get_metadata_for_index(
        index,
        proxy_manager,
        cache=meta_cache,
        api_key=api_key,
        debug=debug,
        timeout=timeout,
        retries=retries,
        backoff_factor=backoff_factor,
        cache_ttl=cache_ttl,
        session=session,
    )

    result = {
        "main_data": main_data,
        "metadata": metadata_,
    }

    def build_df(file_name="output.xlsx"):
        res = False
        with pd.ExcelWriter(file_name) as writer:
            for sheet_name, df in result.items():
                if isinstance(df, pd.DataFrame):
                    df.to_excel(writer, sheet_name=sheet_name, index=True)
                    res = True
        if res:
            print(f" writing file :  [{file_name}] ")

    return Result(main_data, metadata_, build_df)


__all__ = ("get_series_exp", "get_metadata", "Result")

