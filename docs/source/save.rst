save Function
=============

The ``save`` function (and CLI ``evdspy save``) writes ``EVDS_API_KEY=...`` into your local ``.env`` file and activates it for the current Python session.

.. code-block:: python

    from evdspy import save

    # Write EVDS_API_KEY into ./.env
    save("YOUR_API_KEY")

    # Or prompt interactively
    save()

.. note::
   Make sure ``.env`` is listed in ``.gitignore`` so your API key is never committed to version control. Legacy ``APIKEY_FOLDER`` storage has been removed.
