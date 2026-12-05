from typing import Union, Any, Optional, Tuple, Dict, Literal
from datetime import datetime

import pandas as pd

from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig


def initial_api_process_when_given(api_key: Optional[str] = None) -> None:
    from evdspy.EVDSlocal.config.apikey_class import ApikeyClass

    if api_key is None:
        return
    if ApikeyClass().get_valid_api_key(check=False) is False:
        from evdspy.EVDSlocal.initial.load_commands_cmds_to_load import save_apikey

        save_apikey(api_key)


from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    default_start_date_fnc,
    default_end_date_fnc,
)

import pandas as pd
from datetime import datetime

def we_should_split(df: pd.DataFrame, start_date: str = "01-01-2000") -> bool:
    """
    Optimized check for missing weekly data. 
    Avoids full-column conversion for maximum speed.
    """
    if not isinstance(df, pd.DataFrame) or len(df) < 2:
        return False

    try:
        val0 = df["Tarih"].iloc[0]
        val1 = df["Tarih"].iloc[1]

        d0 = pd.to_datetime(val0)
        d1 = pd.to_datetime(val1)

        if (d1 - d0).days != 7:
            return False

        start_ts = pd.to_datetime(start_date, dayfirst=True)
        return (d0 - start_ts).days >= 6

    except Exception:
        return False



def get_series(
    index: Union[str, tuple[Any, ...]],
    start_date: str = default_start_date_fnc(),
    end_date: str = default_end_date_fnc(),
    frequency: Union[
        Literal[
            "monthly",
            "quarterly",
            "weekly",
            "annually",
            "semimonthly",
            "semiannually",
            "business",
            None,
        ]
    ] = None,
    formulas: Union[Literal["level", "percentage_change", "difference"], None] = None,
    aggregation: Union[
        Literal["avg", "min", "max", "first", "last", "sum", None], None
    ] = None,
    cache: bool = False,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    debug: bool = False,
    api_key: Optional[str] = None,
    basic: bool = True,
):

    df = get_series_internal(
        index=index,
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
    )

    if we_should_split(df):
        # for now just weekly data case
        f_date = df["Tarih"].iloc[0]
        f_date = pd.to_datetime(f_date) - pd.Timedelta(days=7)
        end_date = f_date.strftime("%d-%m-%Y")
        df2 = get_series_internal(
            index=index,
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
        )
        if df2 is not None and not isinstance(df, bool) and not df2.empty:
            df = pd.concat([df2, df], ignore_index=True)
    return df


def get_series_internal(
    index: Union[str, tuple[Any, ...]],
    start_date: str = default_start_date_fnc(),
    end_date: str = default_end_date_fnc(),
    frequency: Union[
        Literal[
            "monthly",
            "quarterly",
            "weekly",
            "annually",
            "semimonthly",
            "semiannually",
            "business",
            None,
        ]
    ] = None,
    formulas: Union[Literal["level", "percentage_change", "difference"], None] = None,
    aggregation: Union[
        Literal["avg", "min", "max", "first", "last", "sum", None], None
    ] = None,
    cache: bool = False,
    proxy: Optional[str] = None,
    proxies: Optional[dict[str, str]] = None,
    no_proxy: bool = False,
    debug: bool = False,
    api_key: Optional[str] = None,
    basic: bool = True,
) -> Union[pd.DataFrame, RequestConfig]:
    """
    Retrieves economic data series from the specified API and returns it as a pandas DataFrame.
    Parameters
    ----------
    index : str or tuple of str
        The identifier(s) for the data series to fetch. Can be a single string for one series or a tuple of strings for multiple series.
    start_date : str, optional
        The start date for the data retrieval in 'DD-MM-YYYY' format, by default calls default_start_date_fnc().
    end_date : str, optional
        The end date for the data retrieval in 'DD-MM-YYYY' format, by default calls default_end_date_fnc().
    frequency : str, optional
        The frequency at which data should be retrieved.
        daily | business | weekly | semimonthly | monthly | quarterly | semiannually | annually
        or an EVDS code 1-8. Aliases such as 'yearly', 'quarter', 'month', 'week', 'semi-annual'
        are accepted; unknown values raise ValueError.
    formulas : str or tuple of str, optional
        The computation methods to apply to the data series
        level | percentage_change | difference | year_to_year_percent_change | year_to_year_differences
    aggregation : str or tuple of str, optional
        The aggregation methods to apply to the data, similar to formulas.
        avg |min | max | first | last | sum
    cache : bool, optional
        If True, uses cached data when available to speed up the data retrieval process, by default False.
    proxy : str, optional
        The URL of the proxy server to use for the requests, by default None.
    proxies : dict, optional
        A dictionary of proxies to use for the request, by default None.
    debug : bool, optional
        If True, runs the function in debug mode, providing additional debug information without making a real API request, by default False.
    api_key : str, optional
        The API key required for accessing the data, by default None.
        When it was given for the first time it will be saved to a file for the subsequent requests.
        alternatively it may be saved by save("APIKEY") function or $ evdspy save [from console]
    Returns
    -------
    pd.DataFrame
        A pandas DataFrame containing the retrieved data series.
    Raises
    ------
    ValueError
        If an invalid API key is provided or required parameters are missing.
    """

    from evdspy.EVDSlocal.index_requests.user_requests import (
        RequestConfig,
        ProxyManager,
        UrlBuilder,
        DataProcessor,
    )
    from evdspy.EVDSlocal.index_requests.user_requests.Api_requester import ApiRequester

    # ............initial_api_process_when_given...............
    initial_api_process_when_given(api_key)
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
    api_requester = ApiRequester(url_builder, proxy_manager)

    if debug:
        return api_requester.dry_request()
    # ............DataProcessor................................
    data_processor = DataProcessor(api_requester(), config=config)
    df = data_processor()
    if basic:
        df = convert(df)
    return df


def convert(df):
    try:
        df.reset_index(inplace=True)
        # df["index"] = df["index"].dt.date
        df.drop(["Tarih_string"], inplace=True, axis=1)
        return df
    except:
        return df


def test_get_series2(capsys):
    with capsys.disabled():
        # setup()
        df = get_series("TP.ODEMGZS.BDTTOPLAM", cache=False)
        assert isinstance(df, pd.DataFrame)


def t_stream():
    import streamlit as st

    df = get_series("TP.ODEMGZS.BDTTOPLAM", cache=True)
    st.write(df)


__all__ = ("get_series",)
