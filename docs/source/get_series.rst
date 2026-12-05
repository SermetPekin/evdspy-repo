get_series Function
===================

The ``get_series`` function retrieves economic data series from the CBRT EVDS3 API as a ``pandas.DataFrame``.

Parameters
----------
index : str or sequence of str
    Series code, tuple/list of codes, multi-line template string (``#`` comments supported), or datagroup code (``bie_...``).

start_date : str, datetime.date, datetime.datetime, or pd.Timestamp, optional
    Start date in ``"YYYY-MM-DD"``, ``"DD-MM-YYYY"``, or date object format. Defaults to ``default_start_date_fnc()``.

end_date : str, datetime.date, datetime.datetime, or pd.Timestamp, optional
    End date in ``"YYYY-MM-DD"``, ``"DD-MM-YYYY"``, or date object format. Defaults to ``default_end_date_fnc()``.

frequency : str or int, optional
    Canonical name, alias (case/spaces/``-``/``_`` ignored), or EVDS code ``1``–``8``:
    ``daily`` (1, ``day``), ``business`` (2, ``workday``), ``weekly`` (3, ``week``),
    ``semimonthly`` (4), ``monthly`` (5, ``month``), ``quarterly`` (6, ``quarter``),
    ``semiannually`` (7, ``half-yearly``), ``annually`` (8, ``yearly``).
    Unknown values raise ``ValueError``.

formulas : str, int, or sequence, optional
    Per-series formula code ``0``–``8`` or name/alias: ``level`` (0), ``percentage_change``/``pct`` (1),
    ``difference``/``diff`` (2), ``year_to_year_percent_change``/``yoy`` (3),
    ``year_to_year_differences``/``yoy_diff`` (4), ``percentage_change_compared``/``ytd_pct`` (5),
    ``difference_compared``/``ytd_diff`` (6), ``moving_average``/``ma`` (7), ``moving_sum``/``msum`` (8).

aggregation : str or sequence, optional
    Per-series aggregation: ``avg`` (``mean``), ``min``, ``max``, ``first`` (``start``),
    ``last`` (``end``), ``sum`` (``total``).

paginate : bool, default True
    Automatically pages backwards past EVDS's 1,000-row limit so long ranges never silently truncate.

parse_dates : bool, default True
    Parses ``Tarih`` into period-start ``pd.Timestamp`` values across all frequencies and aggregations.
    Pass ``False`` to keep raw EVDS date strings.

align_start_date : bool, default False
    If ``True``, snaps ``start_date`` to the first day of ``monthly``, ``quarterly``, ``semiannually``,
    or ``annually`` periods so EVDS3 never silently drops a partial leading period.

basic : bool, default True
    If ``True``, returns ``Tarih`` as a regular column. If ``False``, returns a ``DatetimeIndex`` named ``Tarih``.

cache / cache_ttl : bool / str or timedelta, default False / "daily"
    Enables JSON disk caching under ``~/.cache/evdspy/json`` with live TTL evaluation.

timeout / retries : float / int, default 30.0 / 3
    HTTP timeout in seconds and automatic retry count with backoff on ``429``/``502``/``503``/``504`` and timeouts.

proxy / proxies / no_proxy : optional
    Proxy configuration (also reads ``http_proxy``/``https_proxy`` from ``.env``).

api_key : str, optional
    Explicit EVDS API key (resolved lazily from ``EVDS_API_KEY`` / ``.env`` if omitted).

debug : bool, default False
    Dry run: prints the constructed URL and returns ``RequestConfig`` without making an HTTP request.

Returns
-------
pd.DataFrame
    DataFrame with a ``Tarih`` column (or ``DatetimeIndex`` when ``basic=False``) and one float column per series.

Raises
------
ValueError, EvdsAuthError, EvdsEmptyDataError, EvdsRequestError

Examples
--------

.. code-block:: python

    from datetime import date
    from evdspy import get_series

    # Long daily range (automatically paginated past 1,000 rows)
    usd = get_series("TP.DK.USD.A.YTL", start_date="2015-01-01", end_date="2025-12-31")

    # Monthly YoY CPI + monthly average USD/TRY with DatetimeIndex
    df = get_series(
        ("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"),
        start_date=date(2020, 1, 1),
        frequency="month",
        formulas=("yoy", "level"),
        aggregation=("last", "mean"),
        basic=False,
        cache=True,
    )
