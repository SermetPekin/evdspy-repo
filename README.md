
[![Python package](https://github.com/SermetPekin/evdspy-repo/actions/workflows/python-package.yml/badge.svg?1)](https://github.com/SermetPekin/evdspy-repo/actions/workflows/python-package.yml?1) [![PyPI](https://img.shields.io/pypi/v/evdspy)](https://img.shields.io/pypi/v/evdspy) [![Supported Python Versions](https://img.shields.io/pypi/pyversions/evdspy)](https://pypi.org/project/evdspy/) [![Downloads](https://static.pepy.tech/badge/evdspy)](https://pepy.tech/project/evdspy) [![Downloads](https://static.pepy.tech/badge/evdspy/month)](https://pepy.tech/project/evdspy) [![Downloads](https://pepy.tech/badge/evdspy/week)](https://pepy.tech/project/evdspy)


[![Pypi Windows Server](https://github.com/SermetPekin/evdspy-repo/actions/workflows/pypi_win.yml/badge.svg?1)](https://github.com/SermetPekin/evdspy-repo/actions/workflows/pypi_win.yml?1)
[![Pypi Ubuntu Server](https://github.com/SermetPekin/evdspy-repo/actions/workflows/pypi.yml/badge.svg?2)](https://github.com/SermetPekin/evdspy-repo/actions/workflows/pypi.yml?2)

## Documentation
[Documentation](https://evdspy-repo.readthedocs.io/en/latest/home.html)

## evdspy

### installation
    pip install evdspy -U


### Updated on this version (2.3.0)
- **HTTP resilience & pooling**: shared `requests.Session`, default `timeout=30`, and automatic exponential backoff retries on `429` / `502` / `503` / `504` and transient network timeouts.
- **Validated `formulas` & `aggregation` with aliases**: accepts `aggregation="mean"`, `"total"`, `"start"`, `"end"` and `formulas="yoy"`, `"pct"`, `"diff"`, `"ma"`, `"msum"`; unknown values or tuple length mismatches raise clear `ValueError`s before making any request.
- **JSON disk cache with live TTL**: replaces pickled responses with portable UTF-8 JSON under `~/.cache/evdspy/json`, supports dynamic `cache_ttl` (`"daily"`, `"hourly"`, `"nocache"`, seconds, or `datetime.timedelta`), and uses Python `logging` instead of printing to stdout.
- **Series discovery helpers**: `get_categories()`, `get_datagroups(category_id=...)`, `search_datagroups(query)`, and `search_series(query, datagroup=...)` return clean pandas DataFrames.
- **`EvdsClient` class**: reusable stateful client sharing configuration and an HTTP session (`with EvdsClient(api_key=..., cache=True) as client:`).
- **Cleaner packaging & faster imports**: moved `pytest` out of runtime dependencies, fixed Poetry 2.x group config, removed the double slash from EVDS URLs, and made legacy CLI/menu helpers lazy-loaded via PEP 562.
- **Built-in pagination (2.2.0)**: `paginate=True` (default) automatically pages backwards past EVDS's 1,000-row limit.
- **Consistent dates & flexible date inputs (2.2.0)**: `Tarih` is always used as the date column (never `index`), `parse_dates=True` normalizes all frequencies into period-start `Timestamp`s, and `start_date`/`end_date` accept `"YYYY-MM-DD"`, `datetime.date`/`datetime.datetime`, and `"DD-MM-YYYY"`.
- **Lazy `EVDS_API_KEY`, typed exceptions & `get_metadata()` (2.2.0)**: `EVDS_API_KEY` is read at request time, failures raise `EvdsAuthError`/`EvdsEmptyDataError`/`EvdsRequestError`, and `get_metadata(codes)` fetches metadata without downloading observations.
- ***frequency*** accepts aliases such as `yearly`, `quarter`, `month`, `week`, `semi-annual` and codes 1-8; unknown values raise a `ValueError` instead of silently returning daily data (2.1.5).
- ***AI agent skill*** added: `evdspy` ships a [`SKILL.md`](evdspy/skills/evdspy/SKILL.md) that teaches AI coding assistants (Claude Code, Cursor, Codex, Copilot, …) how to use this package correctly. See [Using evdspy with AI assistants](#using-evdspy-with-ai-assistants-skill).
- ***get_series_exp*** function was added 

    see [Documentation](https://evdspy-repo.readthedocs.io/en/latest/home.html)  for its usage and result data types 

## Using evdspy with AI assistants (SKILL)

`evdspy` includes an agent skill at [`evdspy/skills/evdspy/SKILL.md`](evdspy/skills/evdspy/SKILL.md).
It gives an AI assistant what it needs to write working evdspy code on the first try:

- API key setup (`.env`, environment variable, `api_key=`, `save()`)
- every `get_series` / `get_series_exp` / `get_metadata` parameter, with the allowed `frequency`, `formulas`, `aggregation`, `paginate`, and `parse_dates` options
- normalized date output (`Tarih` period-start timestamps across all frequencies, flexible `YYYY-MM-DD` / `DD-MM-YYYY` / `datetime.date` inputs, and typed exceptions)
- checked series codes (current CPI is `TP.TUKFIY2025.GENEL`; `TP.FG.J0` is archived), datagroups (`bie_...`), recipes, and a troubleshooting table

The skill is installed with the package (`pip install -U evdspy`), so you can copy it from there.

### Claude Code

```bash
# for all your projects (personal skill)
mkdir -p ~/.claude/skills
cp -r "$(python -c 'import evdspy, os; print(os.path.join(os.path.dirname(evdspy.__file__), "skills", "evdspy"))')" ~/.claude/skills/

# or only for the current project (commit it to share with your team)
mkdir -p .claude/skills
cp -r "$(python -c 'import evdspy, os; print(os.path.join(os.path.dirname(evdspy.__file__), "skills", "evdspy"))')" .claude/skills/
```

Without pip, download it straight from GitHub:

```bash
mkdir -p ~/.claude/skills/evdspy
curl -fsSL https://raw.githubusercontent.com/SermetPekin/evdspy-repo/main/evdspy/skills/evdspy/SKILL.md \
     -o ~/.claude/skills/evdspy/SKILL.md
```

Claude Code finds the skill automatically. It loads the skill when you ask for things like
*"get Turkish CPI inflation since 2020 from EVDS and plot it"*, or you can run it directly with `/evdspy`.

### Other AI tools (Cursor, GitHub Copilot, Codex, Gemini CLI, …)

`SKILL.md` is plain Markdown with a short YAML header, so any assistant can read it:

- **Codex / agents that read `AGENTS.md`**: copy the file into your project and add a line to `AGENTS.md`, e.g. `For EVDS / evdspy tasks, follow docs/evdspy-SKILL.md.`
- **Cursor**: save it as `.cursor/rules/evdspy.md` (or `.mdc`).
- **GitHub Copilot**: append its content to `.github/copilot-instructions.md`.
- **Chat assistants**: attach or paste the file at the start of the conversation.

Find the installed copy with:

```python
import evdspy, os
print(os.path.join(os.path.dirname(evdspy.__file__), "skills", "evdspy", "SKILL.md"))
```

### other alternative libraries 
### evdschat
**[![evdschat](https://img.shields.io/badge/evdschat-python-green)](https://github.com/SermetPekin/evdschat)**
 
package for extended usage of evdspy package.  – An open-source RAG application for data aggregation with PyPI.
 
### evdscpp
**[ ![evdscpp](https://img.shields.io/badge/evdscpp-C++-brightgreen) ](https://github.com/SermetPekin/evdscpp)**
C++ library to retrieve data from CBRT API.
package for extended usage of C++ header only package.




### api_key usage with evdspy python package

 >   api key will be read from .env file on load if available.  

### .env file  [Alternative 1] 

You may create a .env file in your work environment and write your api key as follows.
Script will load your api key from this file on load if available. 

```bash 
    # filename : `.env`  
    EVDS_API_KEY=AxByCzDsFoGmHeIgJaKrLbMaNgOe
```

## Proxy from .env file 

You may also define your proxies as below in your `.env` file. 
Script will load your proxies from this file if they exist. 

```bash 
# example `.env`  file content 

EVDS_API_KEY=AxByCzDsFoGmHeIgJaKrLbMaNgOe
http_proxy=http://proxy.example.com:80
https_proxy=http://proxy.example.com:80

```



### api_key inside get_series function [Alternative 2]

> if `.env` file exists in the current working directory, function does not need `api_key` parameter.

```python
from evdspy import get_series 

template = """
TP.TSANAY2021.BCD
TP.TSANAY2021.MIGING
TP.TSANAY2021.MIGDCOG
TP.TSANAY2021.MIGNDCOG
TP.TSANAY2021.MIGNRGXE
TP.TSANAY2021.MIGCAG
TP.TSANAY2021.CHTCM
TP.TSANAY2021.CHTC
TP.TSANAY2021.CLTCM
TP.TSANAY2021.CLTC


"""
df = get_series(template, api_key="YOUR_API_KEY")

print(df)

"""

```
```python

from evdspy import get_series , get_series_exp 
CPI = """
TP.FG.J0  # Consumer Price Index 
"""

inf_exp_market_part = """

TP.ENFBEK.PKA12ENF # Annual inflation expectations of market participants (12-month ahead, %) 

"""
inf_exp_real_sector = """

TP.ENFBEK.IYA12ENF # Annual inflation expectations of real sector (12-month ahead, %) 

"""


for index  in [CPI, inf_exp_market_part, inf_exp_real_sector]:
    res = get_series_exp(index , cache = True  , start_date = "01-01-2010" )
    print(res.data)
    print(res.metadata)

```

### datagroup names can be used to retrieve multiple series 

```python 


from evdspy import get_series_exp 
cpi_table = """
bie_tukfiy4  # CPI 
"""
inf_exp_table = """
bie_enfbek   # inflation expectations 

"""
reserves_table = """
bie_abres2   # reserves 

"""

def clean_name(name : str ) : 
    return name.replace("\n" , "" ).replace(" " , "") 


for index in [cpi_table, inf_exp_table, reserves_table]:
    res = get_series_exp(index, cache=True, start_date="01-01-2010")
    print(res.data)
    print(res.metadata)
    res.to_excel(clean_name(index) + ".xlsx")

```

### Some more examples
```python
from evdspy import get_series
template = '''
    TP.ODEMGZS.ABD
    TP.ODEMGZS.ARJANTIN
    TP.ODEMGZS.BREZILYA

    '''
df = get_series(index=template)
df1 = get_series(index=template, start_date="01-01-2000", frequency="monthly")
df2a = get_series(index='TP.ODEMGZS.ABD', start_date="01-01-2000", frequency="monthly", cache=True)
df2b = get_series(index=('TP.ODEMGZS.ABD', 'TP.ODEMGZS.ARJANTIN',),
                  start_date="01-01-2000",
                  frequency="monthly",
                  cache=True)
df3 = get_series(template, start_date="01-01-2000", frequency="monthly", aggregation="avg")
df4 = get_series(template, start_date="01-01-2000", frequency="monthly", aggregation=("avg", "min", "avg"))
df5 = get_series(template, proxy="http://proxy.example.com:80")
df6 = get_series(template, proxies={
    'http': "http://proxy.example.com:80",
    'https': "http://proxy.example.com:80",
})
```
## get_series
all parameters of get_series function
```python
from typing import Union
import pandas as pd
def get_series(
        index: Union[str, tuple[str]],
        start_date: Union[str, date, datetime] = '01-01-2000',  # 'DD-MM-YYYY', ISO 'YYYY-MM-DD', or date/datetime
        end_date: Union[str, date, datetime] = '01-01-2100',
        frequency: str = None,  # | daily | business | weekly | semimonthly | monthly | quarterly | semiannually | annually  (or code 1-8)
        formulas: str = None,  # | level | percentage_change | difference |
        #   | year_to_year_percent_change | year_to_year_differences |
        aggregation: str = None,  # | avg      |min    | max    | first    | last    |    sum
        cache: bool = False,
        proxy: str = None,
        proxies: dict = None,
        no_proxy: bool = False,
        debug: bool = False,
        api_key: str = None,
        basic: bool = True,
        paginate: bool = True,
        parse_dates: bool = True,
) -> pd.DataFrame:
    ...
"""proxy
proxy = "http://proxy.example.com:80"
"""
"""proxies
proxies = {
            'http':  "http://proxy.example.com:80",
            'https':  "http://proxy.example.com:80",
        }
"""
```

### frequency names and aliases

`frequency` accepts the canonical names, common aliases (case, spaces, `-` and `_` are ignored) or the EVDS codes 1-8.
Unknown values raise a `ValueError` (before 2.1.5 they silently returned daily data).

| Code | Name | Also accepted |
|---|---|---|
| 1 | `daily` | `day`, `d` |
| 2 | `business` | `business day`, `workday`, `b` |
| 3 | `weekly` | `week`, `w` |
| 4 | `semimonthly` | `semi-monthly`, `twice monthly` |
| 5 | `monthly` | `month`, `m` |
| 6 | `quarterly` | `quarter`, `q` |
| 7 | `semiannually` | `semiannual`, `semi-annual`, `half-yearly`, `biannual` |
| 8 | `annually` | `annual`, `yearly`, `year`, `a`, `y` |

```python
get_series("TP.DK.USD.A.YTL", frequency="yearly", aggregation="avg")   # same as "annually" or 8
```

## Documentation

Here is the documentation for other functions and details. 

[Documentation](https://evdspy-repo.readthedocs.io/en/latest/)

### About
***evdspy*** is an open source python interface which helps you make efficient requests by caching results (storing a
dict using hashable parameters in order to avoid redundant requests), it provides a user friendly
menu to ask data from the institution's API service.
It is a Python interface to make requests from (CBRT) EVDS API Server. Fast, efficient and user friendly solution.
Caches results to avoid redundant requests. Creates excel files reading configuration text file that can be easily
created from the menu or console. Provides visual menu to the user. It is extendable and importable for user's own
python projects.

### installation
    pip install evdspy -U

## Documentation

Here is the documentation for other functions and details. 
[Documentation](https://evdspy-repo.readthedocs.io/en/latest/home.html)




## How to get an API key?
***Get a CBRT EVDS API key***
https://evds3.tcmb.gov.tr/login

#### Main page of CBRT EVDS API
https://evds3.tcmb.gov.tr

#### CBRT EVDS API Docs
https://evds3.tcmb.gov.tr/dokumanlar

### About
***evdspy*** is an open source python interface which helps you make efficient requests by caching results (storing a
dict using hashable parameters in order to avoid redundant requests), it provides a user friendly
menu to ask data from the institution's API service.
#### Disclaimer
    We would like inform you that evdspy is not an official package affiliated or endorsed by the CBRT institution.
    It is an open source project with MIT LICENSE therefore following the rules of its
    general MIT LICENSE you may use this interface without creator's permission, extend it or write your own modules
    by importing evdspy's modules, classes or functions to request data from the mentioned API Service following the
    institution's rules and parameters.
