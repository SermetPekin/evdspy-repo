Caching & ``clear_cache``
=========================

When ``cache=True`` is passed to ``get_series``, ``get_series_exp``, ``get_metadata``, or catalog helpers, JSON payloads are cached on disk under ``~/.cache/evdspy/json``.

Cache TTL (``cache_ttl``)
-------------------------

TTL is evaluated dynamically on every call:

- ``"daily"`` (default): valid while cached on the same local calendar date.
- ``"hourly"``: valid within the same hour.
- ``"nocache"``: bypasses cached entries.
- ``int`` / ``float``: lifetime in seconds.
- ``datetime.timedelta``: custom duration (e.g. ``timedelta(hours=6)``).

.. code-block:: python

    from datetime import timedelta
    from evdspy import get_series, clear_cache

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2024-01-01",
        cache=True,
        cache_ttl=timedelta(hours=6),
    )

    # Clear all cached files under ~/.cache/evdspy
    clear_cache()
