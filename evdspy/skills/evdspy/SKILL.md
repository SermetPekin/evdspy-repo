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
from evdspy import get_series, get_series_exp, get_metadata

df = get_series("TP.TUKFIY2025.GENEL")         # CPI, all dates since 01-01-2000
df = get_series("TP.DK.USD.A.YTL", start_date="2024-01-01", end_date="2024-12-31")
meta = get_metadata("TP.TUKFIY2025.GENEL")     # metadata only, no observations downloaded
```

### `get_series(...) -> pd.DataFrame`

| Parameter | Default | Notes |
|---|---|---|
| `index` | — | One series code, a tuple/list of codes, a multi-line template string, or a datagroup (`bie_...`) |
| `start_date` | `"01-01-2000"` | Accepts `"DD-MM-YYYY"`, ISO `"YYYY-MM-DD"`, or `datetime.date`/`datetime.datetime` (evdspy ≥ 2.2.0). Overridable via env var `START_DATE` |
| `end_date` | `"01-01-2100"` | Same flexible formats as `start_date`. Overridable via env var `END_DATE` |
| `frequency` | `None` (series' native) | `daily`, `business`, `weekly`, `semimonthly`, `monthly`, `quarterly`, `semiannually`, `annually`, or code 1–8. Aliases accepted — see section 4 |
| `formulas` | `None` (level) | `level`, `percentage_change`, `difference`, `year_to_year_percent_change`, `year_to_year_differences`, `percentage_change_compared`, `difference_compared`, `moving_average`, `moving_sum` |
| `aggregation` | `None` | How to aggregate when converting to a lower frequency: `avg`, `min`, `max`, `first`, `last`, `sum` |
| `cache` | `False` | `True` caches responses on disk (`~/.cache/evdspy`) to avoid repeat requests |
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

CLI (installed as `evdspy`): `evdspy help`, `evdspy save`, `evdspy menu` (interactive menu),
`evdspy setup`, `evdspy create series`, `evdspy get`.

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
1. Browse https://evds3.tcmb.gov.tr, open a series, copy its code (e.g. `TP.TUKFIY2025.GENEL`).
2. Call `get_series_exp(code).metadata` to confirm what a code is before relying on it.
3. Ask the user for the code if unsure — do not invent codes.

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
If a series' latest data is old, check `get_series_exp(code).metadata["SERIE.NAME.ENG"]` and
look for the replacement series/datagroup on the EVDS site.

## 6. Recipes

**`tidy` — clean, datetime-indexed frame for analysis or plotting** (works for every frequency;
each period is dated at its start: `2023-S2` → 2023-07-01, `2023` → 2023-01-01)
```python
import pandas as pd

def tidy(df: pd.DataFrame) -> pd.DataFrame:
    """Normalise any get_series output: DatetimeIndex named 'date', series columns only."""
    date_col = "Tarih" if "Tarih" in df.columns else df.columns[0]   # 'Tarih' or 'index'
    s = df[date_col].astype(str).str.strip()
    s = (s.str.replace(r"^(\d{4})$", r"\1-01-01", regex=True)        # annual: 2023
          .str.replace(r"^(\d{4})-S1$", r"\1-01-01", regex=True)     # semiannual: 2023-S1
          .str.replace(r"^(\d{4})-S2$", r"\1-07-01", regex=True)
          .str.replace(r"^(\d{4})-Q(\d)$", r"\1Q\2", regex=True))    # quarterly: 2023-Q1
    out = df.drop(columns=[date_col])
    out.index = pd.Index(
        [pd.Period(x, "Q").start_time if "Q" in x else pd.to_datetime(x, dayfirst=x[2:3] == "-", errors="coerce")
         for x in s], name="date")
    return out.drop(columns=[c for c in ("YEARWEEK", "UNIXTIME") if c in out.columns])
```

**Annual CPI inflation, monthly, to Excel**
```python
from evdspy import get_series
df = tidy(get_series("TP.TUKFIY2025.GENEL", start_date="01-01-2020", frequency="monthly",
                     formulas="year_to_year_percent_change", cache=True))
df = df.rename(columns={"TP.TUKFIY2025.GENEL-3": "cpi_yoy"}).dropna()
df.to_excel("cpi_yoy.xlsx")
```

**Monthly average USD/TRY and EUR/TRY**
```python
df = tidy(get_series(("TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"),
                     start_date="01-01-2020", frequency="monthly", aggregation="avg"))
```

**Data + metadata for several tables**
```python
for group in ("bie_enfbek", "bie_abres2"):
    res = get_series_exp(group, cache=True, start_date="01-01-2015")
    res.to_excel(f"{group}.xlsx")
```

**Check the request without hitting the API**
```python
cfg = get_series("TP.TUKFIY2025.GENEL", frequency="monthly", debug=True)  # prints the URL
```

## 7. Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Returns `None`/`False`, or no data | Missing/invalid API key (section 1); wrong series code; date range with no data |
| Series stops at an old date | Series was archived/rebased — see section 5 |
| Empty or unexpected dates | Dates given as `YYYY-MM-DD` or `MM-DD-YYYY` — must be `DD-MM-YYYY` |
| `ValueError: Unknown frequency ...` | Use a name/alias/code from section 4 |
| Data is daily when monthly was expected | evdspy ≤ 2.1.4 with a misspelled `frequency` (silently fell back to daily) — upgrade or use the canonical name |
| `AssertionError` | `formulas`/`aggregation` tuple length ≠ number of series |
| `KeyError: 'Tarih'` or a series code | Date column is `index` with monthly/quarterly `frequency`; formula columns have a `-N` suffix — use `tidy()` |
| Latest months are `NaN` for some series | Series are published with different lags; `dropna()` per column, not across all |
| Annual dates are `1970-01-01 00:00:00.000002023` | `pd.to_datetime` read the integer year as nanoseconds — use `tidy()` |
| Stale numbers | `cache=True` served an old response — rerun with `cache=False` or call `clear_cache()` |
| Timeouts behind corporate network | Pass `proxy=`/`proxies=` or set `http_proxy`/`https_proxy` in `.env` |

## 8. Guidance for the agent

- Prefer `cache=True` during exploratory/iterative work to avoid hammering the API.
- Always pass dates as `DD-MM-YYYY` strings.
- Never print, log, or commit the user's API key; read it from `.env`/environment.
- When the user describes data in words ("Turkish core inflation", "policy rate"), look up or ask
  for the exact EVDS code instead of guessing; confirm via `get_series_exp(...).metadata`.
- Related projects by the same author: `evdschat` (natural-language/RAG layer on top of evdspy),
  `evdscpp` (C++ client).
