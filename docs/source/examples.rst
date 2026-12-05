Examples
========

Long Daily Series (Automatic Pagination Past 1,000 Rows)
--------------------------------------------------------

.. code-block:: python

    from evdspy import get_series

    usd = get_series("TP.DK.USD.A.YTL", start_date="2015-01-01", end_date="2025-12-31")
    print(len(usd), usd["Tarih"].min(), usd["Tarih"].max())

Monthly YoY CPI Inflation + Monthly Average USD/TRY
---------------------------------------------------

.. code-block:: python

    from datetime import date
    from evdspy import get_series

    df = get_series(
        ("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"),
        start_date=date(2020, 1, 1),
        frequency="month",
        formulas=("yoy", "level"),
        aggregation=("last", "mean"),
        basic=False,  # DatetimeIndex named 'Tarih'
        cache=True,
    )
    print(df.tail())

Live Series Discovery & Metadata
--------------------------------

.. code-block:: python

    from evdspy import get_categories, get_datagroups, get_metadata, search_series

    cats = get_categories()
    usd_codes = search_series("USD", datagroup="bie_dkdovytl")
    meta = get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
    fx_group = get_datagroups(datagroup="bie_dkdovytl")  # includes BIRIMI_EN unit

Readable Labels & Excel Export (``get_series_exp``)
---------------------------------------------------

.. code-block:: python

    from evdspy import get_series_exp

    res = get_series_exp("bie_enfbek", start_date="2020-01-01", cache=True)
    readable_df = res.rename_columns(lang="eng")  # or lang="tr"
    res.to_excel("inflation_expectations.xlsx")

Reusable Client (``EvdsClient``)
--------------------------------

.. code-block:: python

    from datetime import timedelta
    from evdspy import EvdsClient

    with EvdsClient(cache=True, cache_ttl=timedelta(hours=6), timeout=20) as client:
        cpi = client.get_series("TP.TUKFIY2025.GENEL", start_date="2020-01-01", frequency="month", formulas="yoy")
        reserves = client.get_series("TP.AB.TOPLAM", start_date="2020-01-01")
