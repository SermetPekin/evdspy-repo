---
name: evdspy
description: Fetch Turkish macroeconomic and financial time series (inflation/CPI, exchange rates, interest rates, reserves, balance of payments, inflation expectations, tourism, etc.) from the Central Bank of the Republic of Türkiye (CBRT/TCMB) EVDS API using the `evdspy` Python package. Use when the user mentions EVDS, EDDS, TCMB, CBRT, evdspy, series codes like `TP.TUKFIY2025.GENEL` or `TP.DK.USD.A.YTL`, datagroups like `bie_...`, or asks for Turkish economic data as a pandas DataFrame or Excel file.
---

# evdspy — CBRT EVDS data in Python

`evdspy` wraps the EVDS API of the Central Bank of the Republic of Türkiye and returns
pandas DataFrames. It is **not** an official CBRT package.

- Install: `pip install -U evdspy` (Python ≥ 3.10)
- API key: free, from https://evds3.tcmb.gov.tr/login (user profile → API key)
- Series browser: https://evds3.tcmb.gov.tr — official API docs: https://evds3.tcmb.gov.tr/dokumanlar
- Package docs: https://evdspy-repo.readthedocs.io/en/latest/

## 1. API key — set it up before the first request

Pick one. Never hard-code a real key into files you commit.

1. **`.env` file in the working directory** (recommended; loaded automatically, and `EVDS_API_KEY` is resolved lazily at call time in evdspy ≥ 2.2.0 so `load_dotenv()` can be called before or after importing `evdspy`):
   ```bash
   EVDS_API_KEY=YourApiKeyHere
   ```
2. **Environment variable** `EVDS_API_KEY` exported in the shell or set via `os.environ`.
3. **`api_key=` argument** on `get_series(...)`, `get_series_exp(...)`, or `get_metadata(...)`.
4. **Save once**: `from evdspy import save; save("YourApiKeyHere")` or `evdspy save` in a terminal.

In evdspy ≥ 2.2.0, failures raise typed exceptions (`EvdsAuthError`, `EvdsEmptyDataError`, `EvdsRequestError` — all subclasses of `EvdsError`) instead of returning `None`/`False`.

## 2. Core API

```python
from evdspy import (
    EvdsClient,
    get_series,
    get_series_exp,
    get_metadata,
    get_categories,
    get_datagroups,
    search_series,
)

df = get_series("TP.TUKFIY2025.GENEL")         # CPI, all dates since 01-01-2000
df = get_series("TP.DK.USD.A.YTL", start_date="2024-01-01", end_date="2024-12-31")
meta = get_metadata("TP.TUKFIY2025.GENEL")     # metadata only, no observations downloaded
hits = search_series("inflation")              # discover series codes without leaving Python
```

### `get_series(...) -> pd.DataFrame`

| Parameter | Default | Notes |
|---|---|---|
| `index` | — | One series code, a tuple/list of codes, a multi-line template string, or a datagroup (`bie_...`) |
| `start_date` | `"01-01-2000"` | Accepts `"DD-MM-YYYY"`, ISO `"YYYY-MM-DD"`, or `datetime.date`/`datetime.datetime` (evdspy ≥ 2.2.0). Overridable via env var `START_DATE` |
| `end_date` | `"01-01-2100"` | Same flexible formats as `start_date`. Overridable via env var `END_DATE` |
| `frequency` | `None` (series' native) | `daily`, `business`, `weekly`, `semimonthly`, `monthly`, `quarterly`, `semiannually`, `annually`, or code 1–8. Aliases accepted — see section 4 |
| `formulas` | `None` (level) | `level` (0), `percentage_change`/`pct` (1), `difference`/`diff` (2), `year_to_year_percent_change`/`yoy` (3), `year_to_year_differences`/`yoy_diff` (4), `percentage_change_compared`/`ytd_pct` (5), `difference_compared`/`ytd_diff` (6), `moving_average`/`ma` (7), `moving_sum`/`msum` (8) |
| `aggregation` | `None` | How to aggregate when converting to a lower frequency: `avg` (`mean`), `min`, `max`, `first` (`start`), `last` (`end`), `sum` (`total`) |
| `cache` | `False` | `True` caches JSON responses on disk (`~/.cache/evdspy/json`) with live TTL (`cache_ttl="daily"`, `"hourly"`, seconds, or `timedelta`) |
| `timeout` / `retries` | `30.0` / `3` | Request timeout in seconds and automatic retry count with backoff on `429`/`502`/`503`/`504`/timeouts (evdspy ≥ 2.3.0) |
| `proxy` / `proxies` | `None` | `"http://host:port"` or `{"http": ..., "https": ...}`. `http_proxy`/`https_proxy` in `.env` also work |
| `no_proxy` | `False` | `True` bypasses any configured proxy |
| `api_key` | `None` | See section 1 |
| `basic` | `True` | `True` returns `Tarih` as a column; `False` keeps `Tarih` as a `DatetimeIndex` |
| `paginate` | `True` | Automatically pages backwards past EVDS's 1,000-row limit so long daily/weekly ranges do not silently truncate (evdspy ≥ 2.2.0) |
| `parse_dates` | `True` | Normalizes `Tarih` to period-start `pd.Timestamp`s across all frequencies and aggregations (evdspy ≥ 2.2.0). Set `False` for raw EVDS date strings |
| `debug` | `False` | `True` does a **dry run**: builds the request and returns `RequestConfig`, no network call |

Returned DataFrame (evdspy ≥ 2.2.0):

- the date column is **always** named **`Tarih`** (never `index`), with clean period-start `datetime64` timestamps across all frequencies and aggregations (`basic=False` returns a `DatetimeIndex` named `Tarih`);
- one float column per series, named by its code with dots (e.g. `TP.TUKFIY2025.GENEL`);
- with `formulas`, the column gets the formula number as a suffix: `TP.TUKFIY2025.GENEL-3`
  (`year_to_year_percent_change` → `-3`, `percentage_change` → `-1`, … full list in section 4);
- weekly data has an extra `YEARWEEK` column.

### `get_metadata(codes, ...) -> pd.DataFrame`

Lightweight metadata-only query (evdspy ≥ 2.2.0) — reads `START.DATE`, `END.DATE`, `UNIT`, `FREQUENCY.STR`, `SERIE.NAME.ENG`, etc. without downloading any observations:

```python
from evdspy import get_metadata
meta = get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
```

### `get_series_exp(...) -> Result`

Same parameters as `get_series` plus `meta_cache: bool = False`. Returns data **and** metadata:

```python
res = get_series_exp("TP.TUKFIY2025.GENEL", cache=True, start_date="01-01-2024")
res.data        # pd.DataFrame — same as get_series
res.metadata    # pd.DataFrame — series name, unit, frequency, source, etc.
res.to_excel("cpi.xlsx")   # 2 sheets: main_data, metadata  (alias: res.write)
```

Use `get_series_exp` when the user needs series names/units/descriptions, or when you need to
explain what a code means.

### Other helpers

```python
from evdspy import clear_cache, default_start_date_fnc, default_end_date_fnc
clear_cache()   # wipe ~/.cache/evdspy so the next cached call re-downloads
```

CLI (installed as `evdspy`): `evdspy help`, `evdspy save`, `evdspy menu` (interactive terminal menu),
`evdspy ui` (Streamlit web app: search/browse codes, chart, export CSV/Excel, copy code; also `evdspy.ui()`).

## 3. Ways to pass `index`

```python
# single code
get_series("TP.DK.USD.A.YTL")

# several codes -> one DataFrame, one column each
get_series(("TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"))

# template string: one code per line, '#' comments allowed, blank lines ignored
template = """
TP.TUKFIY2025.GENEL  # CPI (2025=100)
TP.ENFBEK.PKA12ENF   # 12-month-ahead inflation expectation, market participants
TP.ENFBEK.IYA12ENF   # 12-month-ahead inflation expectation, real sector
"""
get_series(template, frequency="monthly")

# datagroup (whole table) — codes starting with "bie_"
get_series_exp("bie_enfbek", start_date="01-01-2015")
```

Normalisation done for you: series codes are upper-cased and `_` → `.` (so `tp_dk_usd_a_ytl` works);
datagroup codes (`bie_...`) are kept as written.

## 4. Frequency, formulas, aggregation — rules that bite

- **`frequency` accepts names, aliases and codes** (case, spaces, `-`, `_` ignored), evdspy ≥ 2.1.5:

  | Code | Canonical name | Also accepted |
  |---|---|---|
  | 1 | `daily` | `day`, `d` |
  | 2 | `business` | `business day(s)`, `workday(s)`, `b` |
  | 3 | `weekly` (Friday) | `week`, `w` |
  | 4 | `semimonthly` | `semi-monthly`, `twice monthly`, `half monthly` |
  | 5 | `monthly` | `month`, `m` |
  | 6 | `quarterly` | `quarter`, `q` |
  | 7 | `semiannually` | `semiannual`, `semi-annual`, `half-yearly`, `half year`, `biannual(ly)` |
  | 8 | `annually` | `annual`, `yearly`, `year`, `a`, `y` |

  Anything else (`"biweekly"`, `"bimonthly"`, `"hourly"`, typos, codes outside 1–8) raises
  `ValueError` before any request is made. In evdspy ≤ 2.1.4, unknown names **silently returned
  daily data** — if the user is on an old version, use only the canonical names
  (`pip install -U evdspy` to upgrade).
- `formulas` and `aggregation` are **per series**:
  - a single string → applied to every series;
  - a tuple → must have **exactly one entry per series**, in the same order.
  ```python
  get_series(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"),
             frequency="monthly",
             formulas=("year_to_year_percent_change", "level"),
             aggregation=("last", "avg"))
  ```
- Formula numbers (they show up as column suffixes): `level`=0, `percentage_change`=1,
  `difference`=2, `year_to_year_percent_change`=3, `year_to_year_differences`=4,
  `percentage_change_compared`=5 (vs. end of previous year), `difference_compared`=6,
  `moving_average`=7, `moving_sum`=8.
- When down-sampling (e.g. daily FX → monthly) set `aggregation`: `avg` for rates/prices,
  `last` for end-of-period stocks, `sum` for flows.
- Annual (YoY) inflation from the CPI index: `formulas="year_to_year_percent_change"` with `frequency="monthly"`.
- Long daily/weekly series: `get_series` automatically paginates backwards past EVDS's 1,000-row cap (`paginate=True` by default, evdspy ≥ 2.2.0).

## 5. Finding series codes

EVDS codes are not guessable. Ways to find them:
1. Search directly in Python (evdspy ≥ 2.3.0): `get_categories()`, `get_datagroups(category_id=...)`, `search_datagroups("consumer price")`, `search_series("usd", datagroup="bie_dkdovytl")`.
2. Suggest the user run `evdspy ui` to search/browse codes interactively (it also generates the matching Python code).
3. Browse https://evds3.tcmb.gov.tr, open a series, copy its code (e.g. `TP.TUKFIY2025.GENEL`).
4. Call `get_metadata(code)` (evdspy ≥ 2.2.0; or `get_series_exp(code).metadata`) to confirm what a code is before relying on it.
5. Ask the user for the code if unsure — do not invent codes.

Commonly used codes (verified against EVDS metadata, Dec 2026):

| Code | Meaning | Native freq. |
|---|---|---|
| `TP.TUKFIY2025.GENEL` | CPI, general index (2025=100) — **current CPI series** | monthly |
| `TP.FG.J0` | CPI, general index (2003=100) — **archived, ends Jan 2026**; use only for long history | monthly |
| `TP.DK.USD.A.YTL` | USD/TRY, CBRT buying rate | daily |
| `TP.DK.EUR.A.YTL` | EUR/TRY, CBRT buying rate | daily |
| `TP.ENFBEK.PKA12ENF` | 12-month-ahead inflation expectation, market participants survey (%) | monthly |
| `TP.ENFBEK.IYA12ENF` | 12-month-ahead inflation expectation, real sector (%) | monthly |
| `TP.AB.TOPLAM` | CBRT official reserves, total (million USD) | weekly |
| `bie_tukfiy2025` | Datagroup: CPI 2025=100, all sub-indices (~300 columns) | monthly |
| `bie_enfbek` | Datagroup: inflation expectations | monthly |
| `bie_abres2` | Datagroup: CBRT reserves (gold, FX, total) | weekly |

EVDS series get **rebased and archived** (metadata name ends with `(Archive)` and data stops).
If a series' latest data is old, check `get_metadata(code)["SERIE.NAME.ENG"]` and
look for the replacement series/datagroup on the EVDS site.

## 6. Recipes

In evdspy ≥ 2.2.0, `get_series` parses `Tarih` to period-start `Timestamp`s across every frequency and aggregation (`basic=False` returns a `DatetimeIndex` directly), and automatically paginates past the 1,000-row cap — no custom date-parsing or paging boilerplate needed.

**Annual CPI inflation, monthly, to Excel**
```python
from evdspy import get_series

df = get_series("TP.TUKFIY2025.GENEL", start_date="2020-01-01", frequency="monthly",
                formulas="year_to_year_percent_change", cache=True).set_index("Tarih")
df = df.rename(columns={"TP.TUKFIY2025.GENEL-3": "cpi_yoy"}).dropna()
df.to_excel("cpi_yoy.xlsx")
```

**Monthly average USD/TRY and EUR/TRY**
```python
df = get_series(("TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"),
                start_date="2020-01-01", frequency="monthly", aggregation="avg",
                basic=False)  # DatetimeIndex named 'Tarih'
```

**Inspect series metadata without downloading observations**
```python
from evdspy import get_metadata, get_datagroups

meta = get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
print(meta[["SERIE.CODE", "SERIE.NAME.ENG", "START.DATE", "END.DATE", "FREQUENCY.STR"]])
# Datagroup-level metadata (including unit BIRIMI_EN) via EVDS3 mode=1:
dg = get_datagroups(datagroup="bie_dkdovytl")
```

**Data + metadata for several tables**
```python
from evdspy import get_series_exp

for group in ("bie_enfbek", "bie_abres2"):
    res = get_series_exp(group, cache=True, start_date="2015-01-01")
    res.to_excel(f"{group}.xlsx")
```

**Reusable client with shared HTTP session (evdspy ≥ 2.3.0)**
```python
from datetime import timedelta
from evdspy import EvdsClient

with EvdsClient(cache=True, cache_ttl=timedelta(hours=6), timeout=20) as client:
    cpi = client.get_series("TP.TUKFIY2025.GENEL", start_date="2020-01-01", frequency="month", formulas="yoy")
    fx = client.get_series("TP.DK.USD.A.YTL", start_date="2020-01-01", frequency="month", aggregation="mean")
    meta = client.get_metadata(("TP.TUKFIY2025.GENEL", "TP.DK.USD.A.YTL"))
```

**Check the request without hitting the API**
```python
cfg = get_series("TP.TUKFIY2025.GENEL", frequency="monthly", debug=True)  # prints the URL
```

## 7. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| `EvdsAuthError` (or `None`/`False` on ≤ 2.1.5) | Missing/invalid `EVDS_API_KEY` (section 1) |
| `EvdsEmptyDataError` | Wrong series code or date range with no observations |
| `EvdsRequestError` | Network failure, EVDS HTTP 4xx/5xx, or non-JSON response |
| Series stops at an old date | Series was archived/rebased — check `get_metadata(code)` (section 5) |
| `ValueError: Invalid date ...` | Use `"YYYY-MM-DD"`, `"DD-MM-YYYY"`, or `datetime.date` (avoid `MM-DD-YYYY`; evdspy ≤ 2.1.5 requires `"DD-MM-YYYY"` only) |
| `ValueError: Unknown frequency ...` | Use a name/alias/code from section 4 |
| Data is daily when monthly was expected | evdspy ≤ 2.1.4 with a misspelled `frequency` (silently fell back to daily) — upgrade (`pip install -U evdspy`) or use the canonical name |
| `AssertionError` | `formulas`/`aggregation` tuple length ≠ number of series |
| `KeyError` on a series code | Formula columns have a `-N` suffix (e.g. `TP.TUKFIY2025.GENEL-3`); on evdspy ≤ 2.1.5 the date column was `index` for monthly/quarterly |
| Latest months are `NaN` for some series | Series are published with different lags; `dropna()` per column, not across all |
| Stale numbers | `cache=True` served an old response — rerun with `cache=False` or call `clear_cache()` |
| Timeouts behind corporate network | Pass `proxy=`/`proxies=` or set `http_proxy`/`https_proxy` in `.env` |

## 8. Guidance for the agent

- Prefer `cache=True` during exploratory/iterative work to avoid hammering the API.
- Pass dates as ISO `"YYYY-MM-DD"`, `"DD-MM-YYYY"`, or `datetime.date` (evdspy ≥ 2.2.0; use `"DD-MM-YYYY"` only if targeting evdspy ≤ 2.1.5).
- Never print, log, or commit the user's API key; read it from `.env`/environment.
- When the user describes data in words ("Turkish core inflation", "policy rate"), look up or ask
  for the exact EVDS code instead of guessing; confirm via `get_metadata(code)`.
- Related projects by the same author: `evdschat` (natural-language/RAG layer on top of evdspy),
  `evdscpp` (C++ client).
