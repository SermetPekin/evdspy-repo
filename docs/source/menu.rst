Interactive Menu
================

.. tip::

   For most tasks the :doc:`web_app` (``evdspy ui``) is the easier option: it does
   everything below in your browser, with charts and code generation.

``evdspy`` also ships a terminal menu powered by Rich for exploring EVDS3 categories, searching series codes, fetching data to Excel, and managing your API key and cache.

Launching the Menu
------------------

From the terminal:

.. code-block:: bash

    evdspy menu

Or from Python / IPython:

.. code-block:: python

    from evdspy import menu

    menu()

Available Actions
-----------------

1. **Open web app** — Launch the Streamlit app (same as ``evdspy ui``, see :doc:`web_app`).
2. **Search series** — Search EVDS3 series codes by keyword (across all datagroups or inside a specific ``bie_...`` datagroup) and display matching codes and English/Turkish titles in a table.
3. **Browse categories** — List EVDS3 categories and enter any category ID (including parent categories like ``10`` or ``25``, which automatically expand their subcategories) to view its datagroups.
4. **Fetch series** — Enter a series or datagroup code, start date (``YYYY-MM-DD`` or ``DD-MM-YYYY``), and optional frequency (``month``, ``quarter``, ``yearly``, …) to preview the latest rows and optionally export observations + metadata to ``.xlsx``.
5. **API key status** — Check whether ``EVDS_API_KEY`` is configured (prints an obscured mask, never the raw key).
6. **Save API key to ``.env``** — Prompt for your EVDS3 API key and save ``EVDS_API_KEY=...`` into ``./.env``.
7. **Clear cache** — Delete cached JSON responses under ``~/.cache/evdspy``.
8. **Version** — Print the installed ``evdspy`` version.
9. **Exit** — Quit cleanly (you can also type ``q`` or press ``Ctrl+C``).
