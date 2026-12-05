Error Handling
==============

All EVDS API and data processing errors raise typed exceptions inheriting from ``EvdsError`` (instead of returning ``None`` or ``False``):

- ``EvdsError``: Base exception for all ``evdspy`` API errors.
- ``EvdsAuthError(EvdsError)``: Raised when ``EVDS_API_KEY`` is missing or rejected by EVDS (HTTP 401/403). Exposes ``status_code`` and ``url``.
- ``EvdsEmptyDataError(EvdsError)``: Raised when EVDS returns HTTP 200 with no observations/items for the requested code(s) or date range.
- ``EvdsRequestError(EvdsError)``: Raised on HTTP 4xx/5xx errors, network/timeout failures, or malformed JSON responses. Exposes ``status_code``, ``url``, and ``response_text``.

Invalid parameters (such as unknown ``frequency``, ``aggregation``, ``formulas``, or malformed ``start_date``/``end_date``) raise ``ValueError`` before any network request is made.

Example
-------

.. code-block:: python

    from evdspy import (
        EvdsAuthError,
        EvdsEmptyDataError,
        EvdsRequestError,
        get_series,
    )

    try:
        df = get_series("TP.DK.USD.A.YTL", start_date="2024-01-01")
    except EvdsAuthError:
        print("Missing or invalid EVDS_API_KEY.")
    except EvdsEmptyDataError:
        print("No data found for that series and date range.")
    except EvdsRequestError as exc:
        print(f"EVDS request failed (HTTP {exc.status_code}): {exc}")
