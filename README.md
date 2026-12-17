[![CI (Ubuntu & Windows)](https://github.com/SermetPekin/evdspy-repo/actions/workflows/ci.yml/badge.svg)](https://github.com/SermetPekin/evdspy-repo/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/evdspy)](https://img.shields.io/pypi/v/evdspy)
[![Supported Python Versions](https://img.shields.io/pypi/pyversions/evdspy)](https://pypi.org/project/evdspy/)
[![Downloads](https://static.pepy.tech/badge/evdspy)](https://pepy.tech/project/evdspy)

# evdspy

A clean, modern Python client **and web app** for the **EVDS3 API** of the Central Bank of the Republic of Türkiye (CBRT / TCMB).

```bash
pip install -U evdspy
evdspy ui        # or: evdspy app — search, chart and export EVDS series in your browser
```

<p align="center">
  <img src="https://raw.githubusercontent.com/SermetPekin/evdspy-repo/main/docs/source/images/fetch.png" alt="evdspy web app: a basket of exchange-rate series and datagroups fetched at monthly frequency and charted" width="900">
  <br><em><code>evdspy ui</code>: collect series and whole datagroups in a basket, then chart and export them.</em>
</p>

- **Web app** — `evdspy ui` opens a browser app to find series codes, chart them, export CSV/Excel, and copy ready-to-run Python code. No code needed to get started.
- **Automatic pagination** past EVDS's 1,000-row cap — long daily/weekly ranges never silently lose history.
- **Consistent dates** — `Tarih` is always parsed to period-start `Timestamp`s across all frequencies, and `start_date`/`end_date` accept `"YYYY-MM-DD"`, `"DD-MM-YYYY"`, or `datetime.date`.
- **Live catalog discovery** — browse categories, datagroups, and search series directly in Python (`get_categories`, `get_datagroups`, `search_datagroups`, `search_series`, `get_metadata`).
- **Production-ready HTTP & caching** — shared `requests.Session`, timeouts, automatic retries with backoff, lazy `EVDS_API_KEY` loading, typed exceptions, and JSON disk caching with live TTL.

[Full Documentation (ReadTheDocs)](https://evdspy-repo.readthedocs.io/en/latest/home.html) · [CBRT EVDS3 Portal](https://evds3.tcmb.gov.tr) · [Official EVDS3 API Docs](https://evds3.tcmb.gov.tr/dokumanlar)

---

## Installation

```bash
pip install -U evdspy
```

Requires **Python 3.10+**. The web app (`evdspy ui`) needs **Python 3.11+**, because Streamlit no longer supports 3.10; everything else works on 3.10.

---

## Explore in Your Browser (`evdspy ui`)

The fastest way to find the right series code and see the data:

```bash
evdspy ui        # or: evdspy app (identical)
```

This opens a local web app (built with Streamlit, Python 3.11+) at `http://localhost:8501` (pass `--port 8600` to change ports). Prefer Python? `from evdspy import ui; ui()` or `from evdspy import app; app()` does the same.

**A typical session:**

1. **Search** for `exchange rates` (or **Browse** category → datagroup) and tick the series you want, or add **all series of a datagroup** in one click. They collect in the sidebar **basket**, where you can remove items or jump straight to **Fetch**.

   <img src="https://raw.githubusercontent.com/SermetPekin/evdspy-repo/main/docs/source/images/search.png" alt="Search page: series matching 'buying' ticked and added to the sidebar basket" width="800">

2. **Fetch** the basket: pick dates, frequency (e.g. monthly), aggregation, and a formula (e.g. year-over-year %).
3. Explore the interactive chart, then **download CSV or Excel** (data + metadata sheets), or **copy the generated Python code** into your notebook:

```python
from evdspy import get_series_exp

result = get_series_exp(
    ['TP.DK.USD.A.YTL', 'TP.DK.EUR.A.YTL'],
    start_date='01-01-2023',
    end_date='31-12-2025',
    frequency='monthly',
    aggregation='avg',
)
df = result.data
```

| Page | What it does |
|---|---|
| **Search** | Find **series** (names, codes, tags, optionally inside one `bie_...` datagroup) or **datagroups** (complete EVDS tables). For datagroups you can copy their codes as a ready-made Python list, download the results, or download the full catalog of all EVDS datagroups. Searches are kept in the URL, so you can bookmark them. |
| **Browse** | Drill down from category → datagroup → series. Add selected series, all series, or the **whole datagroup** to the basket. |
| **Fetch** | Chart with zoom, data and metadata tables, CSV / Excel downloads, and the equivalent `get_series_exp(...)` code. Each datagroup in the basket becomes its own table next to your combined series; Excel gets one sheet per table. More than 10 series from one datagroup are downloaded in a single datagroup request. |
| **Settings** | API key status (masked), paste a key for the session or save it to `.env` (checked with EVDS first), cache size and **Clear cache**, version. |

> **Just looking for table names?** Switch **Search** to *Datagroups*, type a topic such as `inflation expectations`, tick the tables you like, and copy the generated list:
>
> ```python
> datagroups = [
>     'bie_enfbek',  # Sectoral Inflation Expectations
> ]
> ```

<p align="center">
  <img src="https://raw.githubusercontent.com/SermetPekin/evdspy-repo/main/docs/source/images/datagroups.png" alt="Datagroup search: two exchange-rate tables ticked, with their codes shown as a Python list" width="800">
</p>

No key yet? Start the app anyway: **Settings** walks you through adding one. The app runs locally and only sends your key to EVDS.

---

## API Key Setup

Get a free API key from your [EVDS3 Profile](https://evds3.tcmb.gov.tr/login) (*Profile → Copy API Key*), then provide it in any of three ways:

1. **`.env` file** (recommended — auto-loaded from the current directory or nearest parent directory):
   ```dotenv
   EVDS_API_KEY=YOUR_API_KEY
   ```
2. **Environment variable** (`EVDS_API_KEY` is resolved lazily at request time, so calling `load_dotenv()` after `import evdspy` works):
   ```bash
   export EVDS_API_KEY=YOUR_API_KEY
   ```
3. **Per-call or client argument**:
   ```python
   df = get_series("TP.DK.USD.A.YTL", api_key="YOUR_API_KEY")
   ```

> Or open `evdspy ui` (or `evdspy app`) → **Settings**, paste your key, and choose **Save to .env**. Make sure `.env` is in `.gitignore`.

---

## Quick Start in Python

```python
from evdspy import get_series

# Daily USD/TRY over 10 years — automatically paginates past EVDS's 1,000-row limit
df = get_series("TP.DK.USD.A.YTL", start_date="2015-01-01", end_date="2025-12-31")
print(df.head())
```

### Multiple Series, Templates & Datagroups

```python
from datetime import date
from evdspy import get_series

# Tuple / list of series with aliases for frequency, aggregation, and formulas
df = get_series(
    ("TP.DK.USD.A.YTL", "TP.TUKFIY2025.GENEL"),
    start_date=date(2020, 1, 1),
    frequency="month",
    aggregation=("mean", "last"),
    formulas=("level", "yoy"),
    basic=False,  # return DatetimeIndex named 'Tarih'
)

# Multi-line template with comments
template = """
TP.TUKFIY2025.GENEL  # CPI (2025=100)
TP.ENFBEK.PKA12ENF   # 12-month-ahead inflation expectation (market participants)
TP.ENFBEK.IYA12ENF   # 12-month-ahead inflation expectation (real sector)
"""
df = get_series(template, start_date="2022-01-01", cache=True)

# Whole datagroup (all series in a table)
reserves = get_series("bie_abres2", start_date="2020-01-01", cache=True)
```

---

## Live Series Discovery & Metadata

> Prefer clicking to typing? `evdspy ui` → **Search** / **Browse** does all of this in the browser and generates the code for you.

Find categories, datagroups, and series codes directly in Python without leaving your notebook or script:

```python
from evdspy import (
    get_categories,
    get_datagroups,
    get_metadata,
    search_datagroups,
    search_series,
)

# 1. List all EVDS3 top-level categories
cats = get_categories()
print(cats[["CATEGORY_ID", "TOPIC_TITLE_ENG"]].head())

# 2. List all datagroups (EVDS3 mode=0), filter by category, or inspect one datagroup (mode=1)
all_groups = get_datagroups()
fx_group = get_datagroups(datagroup="bie_dkdovytl")  # includes unit (BIRIMI_EN), dates, source
cat_groups = get_datagroups(category_id=all_groups["CATEGORY_ID"].iloc[0])

# 3. Search datagroups or series by keyword (case-insensitive, multi-word)
cpi_groups = search_datagroups("consumer price")
usd_series = search_series("USD", datagroup="bie_dkdovytl")
inflation_series = search_series("inflation")  # searches matching datagroups automatically

# 4. Fetch series metadata only (without downloading observations)
meta = get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
print(meta[["SERIE.CODE", "SERIE.NAME.ENG", "START.DATE", "END.DATE", "FREQUENCY.STR"]])
```

---

## Data + Metadata & Excel Export (`get_series_exp`)

```python
from evdspy import get_series_exp

res = get_series_exp("bie_enfbek", start_date="2020-01-01", cache=True)
print(res.data.head())                    # observations DataFrame
print(res.metadata.head())                # series metadata DataFrame
readable = res.rename_columns(lang="eng") # or lang="tr" for Turkish names
res.to_excel("inflation_expectations.xlsx")  # writes 'main_data' and 'metadata' sheets
```

---

## Reusable Client (`EvdsClient`)

For apps, dashboards, and pipelines, use `EvdsClient` to share an HTTP `requests.Session` and default settings across calls:

```python
from datetime import timedelta
from evdspy import EvdsClient

with EvdsClient(cache=True, cache_ttl=timedelta(hours=6), timeout=20, retries=3) as client:
    cpi = client.get_series("TP.TUKFIY2025.GENEL", start_date="2020-01-01", frequency="month", formulas="yoy")
    fx = client.get_series("TP.DK.USD.A.YTL", start_date="2020-01-01", frequency="month", aggregation="mean")
    meta = client.get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
    hits = client.search_series("USD", datagroup="bie_dkdovytl")
```

---

## Parameters & Aliases

### `get_series(...)` key parameters

| Parameter | Default | Description |
|---|---|---|
| `index` | — | Series code, tuple/list of codes, multi-line template, or datagroup (`bie_...`) |
| `start_date` / `end_date` | `"01-01-2000"` / `"01-01-2100"` | Accepts `"YYYY-MM-DD"`, `"DD-MM-YYYY"`, `datetime.date`, `datetime.datetime`, or `pd.Timestamp` |
| `frequency` | `None` | Canonical name, alias, or code `1`–`8` (see table below) |
| `formulas` | `None` | Code `0`–`8` or name/alias, single value or one per series |
| `aggregation` | `None` | `avg`/`mean`, `min`, `max`, `first`/`start`, `last`/`end`, `sum`/`total` |
| `paginate` | `True` | Automatically pages backwards past EVDS's 1,000-row limit |
| `parse_dates` | `True` | Parses `Tarih` to period-start `pd.Timestamp`s (`False` keeps raw EVDS strings) |
| `align_start_date` | `False` | If `True`, snaps `start_date` to the first day of monthly/quarterly/semiannual/annual periods so EVDS3 never silently drops the first period |
| `basic` | `True` | `True` returns `Tarih` as a column; `False` returns a `DatetimeIndex` named `Tarih` |
| `cache` / `cache_ttl` | `False` / `"daily"` | JSON cache under `~/.cache/evdspy/json`; TTL accepts `"daily"`, `"hourly"`, `"nocache"`, seconds, or `timedelta` |
| `timeout` / `retries` | `30.0` / `3` | Request timeout (seconds) and retry count with backoff on `429`/`502`/`503`/`504`/timeouts |
| `proxy` / `proxies` / `no_proxy` | `None` / `None` / `False` | Proxy configuration (also reads `http_proxy`/`https_proxy` from `.env`) |
| `debug` | `False` | Dry run: prints the URL and returns `RequestConfig` without making an HTTP call |

### Frequency names, aliases & codes

Unknown values raise `ValueError` before any network request is made.

| Code | Canonical name | Accepted aliases |
|---|---|---|
| `1` | `daily` | `day`, `d` |
| `2` | `business` | `business day`, `workday`, `b` |
| `3` | `weekly` | `week`, `w` |
| `4` | `semimonthly` | `semi-monthly`, `twice monthly` |
| `5` | `monthly` | `month`, `m` |
| `6` | `quarterly` | `quarter`, `q` |
| `7` | `semiannually` | `semiannual`, `semi-annual`, `half-yearly`, `biannual` |
| `8` | `annually` | `annual`, `yearly`, `year`, `a`, `y` |

### Formula & aggregation aliases

- **Formulas**: `0` (`level`/`raw`), `1` (`percentage_change`/`pct`/`mom`), `2` (`difference`/`diff`), `3` (`year_to_year_percent_change`/`yoy`), `4` (`year_to_year_differences`/`yoy_diff`), `5` (`percentage_change_compared`/`ytd_pct`), `6` (`difference_compared`/`ytd_diff`), `7` (`moving_average`/`ma`), `8` (`moving_sum`/`msum`).
- **Aggregations**: `avg` (`mean`, `average`), `min` (`minimum`), `max` (`maximum`), `first` (`start`, `open`), `last` (`end`, `close`), `sum` (`total`).

---

## Error Handling & Cache Management

All API failures raise typed exceptions inheriting from `EvdsError` (never returning `None` or `False`):

```python
from evdspy import (
    EvdsAuthError,
    EvdsEmptyDataError,
    EvdsRequestError,
    clear_cache,
    get_series,
)

try:
    df = get_series("TP.DK.USD.A.YTL", start_date="2024-01-01", cache=True)
except EvdsAuthError:
    print("Check your EVDS_API_KEY.")
except EvdsEmptyDataError:
    print("No observations in the requested range.")
except EvdsRequestError as exc:
    print(f"EVDS HTTP/network error (status={exc.status_code}): {exc}")

clear_cache()  # clears ~/.cache/evdspy
```

### Proxy via `.env` or arguments

```dotenv
EVDS_API_KEY=YOUR_API_KEY
http_proxy=http://proxy.example.com:80
https_proxy=http://proxy.example.com:80
```

Or per call: `get_series("TP.DK.USD.A.YTL", proxy="http://proxy.example.com:80")` / `no_proxy=True`.

---

## Using evdspy with AI Assistants (`SKILL.md`)

`evdspy` ships an agent skill at [`evdspy/skills/evdspy/SKILL.md`](evdspy/skills/evdspy/SKILL.md) for Claude Code, Cursor, Codex, GitHub Copilot, and other AI coding tools.

```bash
# Install into Claude Code (personal skill)
mkdir -p ~/.claude/skills
cp -r "$(python -c 'import evdspy, os; print(os.path.join(os.path.dirname(evdspy.__file__), "skills", "evdspy"))')" ~/.claude/skills/
```

---

## Related Projects

- **[evdschat](https://github.com/SermetPekin/evdschat)** — Formula DSL (`evdschat.calc`), interactive Formula Playground, saved indicators, and AI + TCMB MCP discovery built on top of `evdspy` and `demetrapy`.
- **[demetrapy](https://github.com/SermetPekin/demetrapy)** — local JDemetra+ seasonal adjustment (`TRAMO/SEATS` and `X-13ARIMA-SEATS`).
- **[evdscpp](https://github.com/SermetPekin/evdscpp)** — header-only C++ client for the CBRT EVDS API.

## Contributors

Thank you to [@onuryuksel17](https://github.com/onuryuksel17) for identifying and proposing fixes for Turkish search and test issues.

## Disclaimer

`evdspy` is an independent open-source project under the MIT License and is **not** affiliated with or endorsed by the Central Bank of the Republic of Türkiye (CBRT / TCMB).
