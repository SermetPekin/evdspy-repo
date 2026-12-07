Introduction
============

.. image:: https://github.com/SermetPekin/evdspy-repo/actions/workflows/ci.yml/badge.svg
    :target: https://github.com/SermetPekin/evdspy-repo/actions/workflows/ci.yml
.. image:: https://img.shields.io/pypi/v/evdspy
    :target: https://pypi.org/project/evdspy/
.. image:: https://img.shields.io/pypi/pyversions/evdspy
    :target: https://pypi.org/project/evdspy/
.. image:: https://pepy.tech/badge/evdspy/week
    :target: https://pepy.tech/project/evdspy

**evdspy** is an open-source Python interface for the **Central Bank of the Republic of Türkiye (CBRT / TCMB) EVDS3 API**.

View Source Code
----------------
GitHub repository: `SermetPekin/evdspy-repo <https://github.com/SermetPekin/evdspy-repo>`_

Key Features (v2.5)
-------------------
- **Automatic Pagination**: ``get_series`` and ``get_series_exp`` automatically page backwards past EVDS's 1,000-row cap (``paginate=True``).
- **Consistent Dates & Flexible Inputs**: ``Tarih`` is always parsed to period-start timestamps across all frequencies and aggregations; ``start_date``/``end_date`` accept ``"YYYY-MM-DD"``, ``"DD-MM-YYYY"``, and ``datetime.date``.
- **Live Series Discovery & Metadata**: Browse categories, datagroups, search series by keyword, and query metadata directly with ``get_categories``, ``get_datagroups``, ``search_datagroups``, ``search_series``, and ``get_metadata``.
- **Reusable Client**: ``EvdsClient`` shares an HTTP ``requests.Session`` and default configuration across requests.
- **Resilient HTTP & JSON Caching**: Connection pooling, default ``timeout=30``, automatic exponential backoff retries on ``429``/``502``/``503``/``504``/timeouts, and UTF-8 JSON disk caching with live TTL (``cache_ttl``).
- **Lazy Auth & Typed Exceptions**: ``EVDS_API_KEY`` is resolved lazily at request time from ``.env`` (current or parent directory), environment variables, or ``api_key=``; failures raise ``EvdsAuthError``, ``EvdsEmptyDataError``, or ``EvdsRequestError``.

Installation
------------
.. code-block:: bash

    pip install -U evdspy

Quick Start
-----------

Create a ``.env`` file in your project root:

.. code-block:: bash

    EVDS_API_KEY=YOUR_API_KEY

Fetch series, discover codes, or use ``EvdsClient``:

.. code-block:: python

    from evdspy import get_series, get_metadata, search_series

    # Fetch daily USD/TRY (automatically paginates past 1,000 rows)
    df = get_series("TP.DK.USD.A.YTL", start_date="2020-01-01", end_date="2025-12-31")
    print(df.head())

    # Search series codes in Python
    hits = search_series("USD", datagroup="bie_dkdovytl")
    print(hits[["SERIE_CODE", "SERIE_NAME_ENG"]])

    # Metadata only (no observations downloaded)
    meta = get_metadata("TP.TUKFIY2025.GENEL")
    print(meta[["SERIE.CODE", "SERIE.NAME.ENG", "START.DATE", "END.DATE"]])

Ecosystem
---------
``evdspy`` is focused strictly on being a fast, lightweight, zero-side-effect EVDS3 data & metadata SDK.
For higher-level macroeconomic workflows built on top of ``evdspy``:

- `evdschat <https://github.com/SermetPekin/evdschat>`_ — Interactive dashboard, Formula Playground, zero-AI Python Formula DSL (``evdschat.calc``), saved indicators, and AI + TCMB MCP discovery.
- `demetrapy <https://github.com/SermetPekin/demetrapy>`_ — Local JDemetra+ seasonal adjustment (``TRAMO/SEATS`` and ``X-13``).
- `evdscpp <https://github.com/SermetPekin/evdscpp>`_ — Header-only C++ client for CBRT EVDS.
