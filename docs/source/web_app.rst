Web App
=======

``evdspy ui`` (or ``evdspy app``) opens a local web app (built with Streamlit) for finding series codes,
previewing data, and exporting it, with no code needed to get started. When you are
ready to automate, it hands you the matching Python code.

.. code-block:: bash

    pip install -U evdspy
    evdspy ui     # or: evdspy app

.. figure:: images/fetch.png
    :alt: Fetch page: a basket of exchange-rate series and datagroups fetched at monthly frequency and charted
    :width: 100%

    The **Fetch** page: three series and two datagroups from the basket, fetched monthly.

Launching the App
-----------------

From the terminal (``evdspy ui`` and ``evdspy app`` are identical):

.. code-block:: bash

    evdspy ui               # or: evdspy app
    evdspy app --port 8600  # choose another port

Or from Python:

.. code-block:: python

    from evdspy import ui, app

    ui()            # opens http://localhost:8501 (same as app())
    app(port=8600)  # choose another port

The app reads ``EVDS_API_KEY`` from your environment or ``.env`` file, exactly
like the library (see :doc:`api_key`). If no key is found, the **Settings**
page lets you enter one.

A Typical Session
-----------------

1. On **Search**, type ``exchange rates`` (or use **Browse** to go from category to
   datagroup) and tick the series you want, or choose **Add all N series** to take
   a whole datagroup at once. They collect in the sidebar basket.

   .. figure:: images/search.png
       :alt: Search page: series matching 'buying' ticked and added to the sidebar basket
       :width: 100%

       Searching ``buying`` inside ``bie_dkdovytl`` and adding three series.

2. On **Fetch**, choose the dates, a frequency such as *Monthly*, an aggregation such
   as *Average*, and optionally a formula such as *Year-over-year % change*.
3. Explore the chart, download **CSV** or **Excel**, or switch to **Python code** and
   copy the generated call:

.. code-block:: python

    from evdspy import get_series_exp

    result = get_series_exp(
        ['TP.DK.USD.A.YTL', 'TP.DK.EUR.A.YTL'],
        start_date='01-01-2023',
        end_date='31-12-2025',
        frequency='monthly',
        aggregation='avg',
    )
    df = result.data

Pages
-----

**Search**
    Switch between *Series* and *Datagroups*. Every word must match.

    * *Series*: searches series names, codes, and tags. Without a datagroup, the
      best-matching datagroups are searched; enter a ``bie_...`` code to search
      inside one datagroup.
    * *Datagroups*: finds complete EVDS tables by name, code, or note. Tick rows
      to add them to the basket and to get their codes as a ready-made Python list
      (names as comments), download the results as CSV, or, with an empty search,
      download the full catalog of every EVDS datagroup.

    .. figure:: images/datagroups.png
        :alt: Datagroup search: two exchange-rate tables ticked, with their codes shown as a Python list
        :width: 100%

        *Datagroups* mode: tick tables to add them or copy their codes.

    The search terms are kept in the URL, so you can bookmark or share a search.

**Browse**
    Pick a category (subcategories are indented) and select a datagroup. A card
    shows its code and frequency with **Add whole datagroup**; below it, add single
    series or all of them. The category's datagroup list can be downloaded as CSV.

**Fetch**
    Fetch the codes in your basket, or type any series or datagroup code.
    Choose the date range, frequency, aggregation, and formula, then:

    * explore an interactive chart (zoom with the slider or mouse wheel),
    * view the data and the EVDS metadata,
    * download **CSV** (current table) or **Excel** (one sheet per table plus metadata),
    * copy the equivalent ``get_series_exp(...)`` call into your own scripts.

**Settings**
    Shows whether an API key is configured (masked). Paste a key to use it for
    the current browser session, or save it to ``./.env``; the key is checked
    against EVDS first. Also shows the size of the on-disk cache with a
    **Clear cache** button, the installed version, and project links.

Datagroups and Series Together
------------------------------

A datagroup in the basket is fetched as **its own table**, while all individual
series are combined into one *Selected series* table. Use the **Table** switcher on
**Fetch** to move between them. Datagroups are kept separate because their dates
and frequency can differ from your other series (for example a daily exchange-rate
table next to monthly CPI).

* Datagroup tables apply the chosen frequency, but EVDS does not accept aggregation
  or formulas for whole datagroups, so those options are skipped there (the app
  says so). Add the datagroup's series individually to apply them.
* Large datagroups chart the first five series; pick others with **Series to chart**.

The Basket
----------

The sidebar basket collects series and datagroups across pages, showing each item's name, code, and type.

* Tables on **Search** and **Browse** show an **In basket** tick, so you can see what
  you already have.
* **Add N selected** adds the ticked rows, and **Add all N series** adds every series in
  the table (only new ones are added; a toast tells you how many).
* **Add whole datagroup** (on **Browse**) or *Datagroups* search adds a complete
  table; it is fetched in one request and shown as its own table.
* Remove an item with its ``×`` button, empty the basket with **Clear basket**, or press
  **Fetch N series** to go straight to the Fetch page with every code filled in.

Notes
-----

* The app needs **Python 3.11 or newer**, because Streamlit no longer supports
  Python 3.10. On 3.10, Streamlit is not installed and ``evdspy ui`` explains this;
  the rest of evdspy works as usual.
* The app runs locally. Your key is only sent to EVDS.
* Catalog lookups are cached for an hour and fetched data for 15 minutes, on top
  of evdspy's own disk cache. Use **Settings → Clear cache** to force fresh data.
* **Fewer requests for big selections:** when more than 10 series in a fetch come
  from the same datagroup, the app downloads that datagroup in one request and keeps
  only the series you picked (a ⚡ note says so, and the generated Python code does the
  same). EVDS does not accept aggregation or formulas on datagroup requests, so with
  either option set the series are fetched individually.
* The app uses a single light theme.
