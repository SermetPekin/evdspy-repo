get_series_exp Function
=======================

The ``get_series_exp`` function fetches both observations and EVDS3 metadata, returning a ``Result`` object with ``.data``, ``.metadata``, and ``.to_excel()`` (alias ``.write()``).

It accepts all parameters of :doc:`get_series` plus ``meta_cache: bool = False``.

Example
-------

.. code-block:: python

    from evdspy import get_series_exp

    res = get_series_exp(
        ("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"),
        start_date="2020-01-01",
        frequency="month",
        aggregation=("last", "mean"),
        cache=True,
        meta_cache=True,
    )
    print(res.data.head())
    print(res.metadata[["SERIE.CODE", "SERIE.NAME.ENG", "START.DATE", "END.DATE"]])
    readable = res.rename_columns(lang="eng")  # or lang="tr" for Turkish names
    res.to_excel("macro_report.xlsx")  # 2 sheets: main_data and metadata

.. note::
   If you only need metadata without downloading observations, use :doc:`catalog` (``get_metadata(codes)``).
