Live Series Discovery & Metadata
================================

``evdspy`` provides first-class EVDS3 catalog functions so you can browse categories, inspect datagroups, search series by keyword, and fetch series metadata without leaving Python.

.. tip::

   To explore the catalog interactively, run ``evdspy ui`` (or ``evdspy app``) and use the **Search** and
   **Browse** pages (see :doc:`web_app`). The same functions documented here power them.

All catalog helpers default to ``cache=True`` (JSON cache with live TTL), resolve ``EVDS_API_KEY`` lazily, and return clean ``pandas.DataFrame`` objects.

``get_categories``
------------------

Returns all EVDS3 top-level categories (``CATEGORY_ID``, ``TOPIC_TITLE_TR``, ``TOPIC_TITLE_ENG``).

.. code-block:: python

    from evdspy import get_categories

    cats = get_categories()
    print(cats[["CATEGORY_ID", "TOPIC_TITLE_ENG"]].head(10))

``get_datagroups``
------------------

Follows the official EVDS3 ``datagroups`` endpoint:

- ``get_datagroups()`` calls ``mode=0`` and returns all datagroups.
- ``get_datagroups(datagroup="bie_dkdovytl")`` calls ``mode=1`` for a single datagroup (includes unit fields ``BIRIMI`` / ``BIRIMI_EN``, ``START_DATE``, ``END_DATE``, and ``DATASOURCE_ENG``).
- ``get_datagroups(category_id=...)`` fetches ``mode=0`` (cached) and filters by ``CATEGORY_ID`` (int, float, or string).

.. code-block:: python

    from evdspy import get_datagroups

    all_groups = get_datagroups()
    fx_info = get_datagroups(datagroup="bie_dkdovytl")
    print(fx_info[["DATAGROUP_CODE", "DATAGROUP_NAME_ENG", "BIRIMI_EN", "START_DATE", "END_DATE"]])

    first_cat = all_groups["CATEGORY_ID"].dropna().iloc[0]
    cat_groups = get_datagroups(category_id=first_cat)

``search_datagroups``
---------------------

Case-insensitive, multi-word keyword search across datagroup codes, Turkish/English names, and notes.
Both catalog searches treat ``I``, ``İ``, ``i``, and ``ı`` as equivalent; other
accented characters remain distinct from their unaccented counterparts.

.. code-block:: python

    from evdspy import search_datagroups

    cpi_groups = search_datagroups("consumer price")
    print(cpi_groups[["DATAGROUP_CODE", "DATAGROUP_NAME_ENG", "FREQUENCY_STR"]])

``search_series``
-----------------

Searches series by keyword — either inside a specific ``datagroup`` or automatically across matching datagroups.

.. code-block:: python

    from evdspy import search_series

    # Direct search inside a known datagroup
    usd = search_series("USD", datagroup="bie_dkdovytl")
    print(usd[["SERIE_CODE", "SERIE_NAME_ENG"]])

    # Automatic discovery across matching datagroups (up to max_datagroups=10)
    inflation = search_series("inflation")
    print(inflation[["SERIE_CODE", "SERIE_NAME_ENG", "DATAGROUP_CODE"]].head())

``get_metadata``
----------------

Queries EVDS3 ``/serieList`` directly without downloading observations. Accepts a single series code, a tuple/list of codes, a multi-line template string, or a ``bie_...`` datagroup code.

.. code-block:: python

    from evdspy import get_metadata

    meta = get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
    print(meta[["SERIE.CODE", "SERIE.NAME.ENG", "START.DATE", "END.DATE", "FREQUENCY.STR"]])
