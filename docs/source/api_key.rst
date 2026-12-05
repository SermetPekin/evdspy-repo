API Key Configuration
=====================

Get a free API key from your `CBRT EVDS3 Profile <https://evds3.tcmb.gov.tr/login>`_ (*Profile → Copy API Key*).

``evdspy`` resolves your API key lazily at request time in this order:

1. Explicit ``api_key=...`` passed to ``get_series(...)`` / ``EvdsClient(...)``.
2. The ``EVDS_API_KEY`` environment variable (can be set or loaded via ``load_dotenv()`` before or after importing ``evdspy``).
3. A local ``.env`` file (auto-discovered from the current directory or nearest parent directory).

.. tip::

   The quickest route: run ``evdspy ui``, open **Settings**, paste your key, and choose
   **Save to .env**. The app checks the key with EVDS before saving it.

Using a ``.env`` File (Recommended)
-----------------------------------

Create a ``.env`` file in your project root (and ensure ``.env`` is in ``.gitignore``):

.. code-block:: bash

    EVDS_API_KEY=YOUR_API_KEY

You can also run ``evdspy save`` (or ``from evdspy import save; save("YOUR_API_KEY")``) to write ``EVDS_API_KEY`` into ``./.env``.

Setting an Environment Variable
-------------------------------

**Linux / macOS**

.. code-block:: bash

    export EVDS_API_KEY="YOUR_API_KEY"

**Windows (PowerShell)**

.. code-block:: powershell

    $env:EVDS_API_KEY = "YOUR_API_KEY"
