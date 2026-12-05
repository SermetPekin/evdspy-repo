EvdsClient
==========

``EvdsClient`` provides a reusable, stateful interface that shares a single ``requests.Session`` and default configuration (``api_key``, ``proxies``, ``cache``, ``cache_ttl``, ``timeout``, ``retries``, ``paginate``, ``parse_dates``, ``basic``) across calls.

Basic Usage
-----------

.. code-block:: python

    from datetime import timedelta
    from evdspy import EvdsClient

    with EvdsClient(
        cache=True,
        cache_ttl=timedelta(hours=6),
        timeout=20,
        retries=3,
    ) as client:
        cpi = client.get_series(
            "TP.TUKFIY2025.GENEL",
            start_date="2020-01-01",
            frequency="month",
            formulas="yoy",
        )
        fx = client.get_series(
            "TP.DK.USD.A.YTL",
            start_date="2020-01-01",
            frequency="month",
            aggregation="mean",
        )
        meta = client.get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
        cats = client.get_categories()
        usd_series = client.search_series("USD", datagroup="bie_dkdovytl")

Available Methods
-----------------

- ``client.get_series(...)``
- ``client.get_series_exp(...)``
- ``client.get_metadata(codes, ...)``
- ``client.get_categories(...)``
- ``client.get_datagroups(category_id=None, datagroup=None, ...)``
- ``client.search_datagroups(query, category_id=None, ...)``
- ``client.search_series(query, datagroup=None, category_id=None, max_datagroups=10, ...)``
- ``client.close()`` (called automatically when exiting a ``with`` block)

Any client default can be overridden per call via keyword arguments (e.g., ``client.get_series(..., cache=False, timeout=60)``).
