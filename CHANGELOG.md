# Changelog

All notable changes to `evdspy` are documented in this file.

## [Unreleased]

## [2.4.1] - 2026-12-05

- **Python 3.10 install fixed**: Streamlit 1.66+ requires Python 3.11, so v2.4.0 could not be installed on Python 3.10 and was never published. Streamlit is now installed automatically on Python 3.11+ only (`python_version >= "3.11"` marker). On Python 3.10 the library works as before and `evdspy ui` prints a clear "needs Python 3.11+" message.

## [2.4.0] - 2026-12-05 (not published)

- **Streamlit web app (`evdspy ui`)**: New browser app (also `evdspy.ui()`) with **Search**, **Browse** (category → datagroup → series), **Fetch** (interactive chart, data/metadata tables, CSV and Excel downloads, copyable `get_series_exp(...)` code), and **Settings** (masked API key status, session key or save to `.env` after validating with EVDS, cache size and clear, version). A sidebar basket collects codes across pages. A minimal light theme ships with the package. `streamlit>=1.68.0` is now a required dependency. The terminal `menu()` gains an **Open web app** entry.
- **Basket redesign**: The sidebar basket is now a compact table of series names and codes with per-row remove buttons, a **Fetch N series** shortcut, and **Clear basket**. Search and Browse tables show an **In basket** tick, and gain **Add all N series** plus, on Browse, **Add `bie_...` as one code** for whole datagroups.
- **Datagroups as basket items**: **Search** gains a *Series / Datagroups* switch. Datagroup search shows codes, English names, and frequencies (translated from Turkish), lets you copy selected codes as a commented Python list, download results as CSV, or download the full catalog (705 datagroups). **Browse** shows a datagroup card with **Add whole datagroup**, and the basket shows a *Type* badge. On **Fetch**, each datagroup is its own table (with a table switcher and a series picker for large charts), alongside one combined table of individual series; Excel exports one sheet per table plus metadata. Datagroup tables skip aggregation and formulas, which EVDS rejects for datagroups, and the app says so.
- **Datagroup shortcut on Fetch**: When more than 10 requested series share a datagroup, the app fetches the whole datagroup in one request and keeps only the picked series (verified identical to per-series results). It skips the shortcut when aggregation or formulas are set, because EVDS rejects those on datagroup requests (HTTP 400). The generated Python code mirrors the same plan. Basket items now remember their datagroup.
- **Light theme only**: Removed the dark mode from the web app.
- **Docs put the web app first**: README and ReadTheDocs now lead with `evdspy ui` (hero install snippet, walkthrough, generated-code example, tips on the API key and catalog pages). The terminal menu remains available and documented under *Other tools* on ReadTheDocs, but is no longer featured in the README.
- **Screenshots in README and docs**: The README and ReadTheDocs home and *Web App* pages now open with screenshots of the app (Fetch chart, Search with the basket, Datagroups search). Images live in `docs/source/images/`.
- **Wider, readable tables**: The sidebar is wider so the basket's name, code, type, and remove columns are all visible; Search and Browse tables use readable headers (Code, Name, Name (TR), Frequency, Start, End, Updated) and clean up double spaces in EVDS names.
- **Removed legacy `config_series.cfg` / `options.cfg` workflow**: Dropped `setup()`, `easy_setup()`, `setup_series()`, `setup_series_steps()`, `check()`, `get()`, `show()`, `create_series_file()`/`csf()`, `create_options_file()`/`cof()`, the `evdspy setup|get|create series|create options` CLI commands, and the supporting `setup_project`, `series_format`, series-file component, and folder-setup modules. Use `get_series()` / `get_series_exp()` / `EvdsClient` instead.

## [2.3.4] - 2026-12-05

- **PEP 561 `evdspy/py.typed`**: Added type marker so `mypy`, `pyright`, and Pylance pick up `evdspy` type hints.
- **Start-date alignment for aggregated queries**: Added `align_start_date: bool = False` on `get_series`, `get_series_exp`, and `EvdsClient` to snap `start_date` to the first day of a monthly/quarterly/semiannual/annual period (preventing EVDS3's silent drop of partial leading periods), and emit a warning when unaligned.
- **Readable column labels**: Added `Result.rename_columns(lang="eng" | "tr", inplace=False)` on `get_series_exp()` results, supporting formula-suffixed columns and duplicate-name disambiguation.
- **Rebuilt interactive `menu()` for EVDS3**: Fixed `MenuMaker` (iterative loop, Ctrl+C/EOF & error handling, `q` exit) and rewired menu actions to working EVDS3 APIs (search series, browse categories/datagroups, fetch series, obscured API key status, save to `.env`, clear cache); removed redundant `save.rst`/`setup.rst`/`menu.rst` docs.
- **Consolidated CI & auto GitHub Releases**: Merged duplicate CI workflows into a single `.github/workflows/ci.yml` (`ubuntu-latest` + `windows-latest`, Python `3.10` & `3.15`) and configured `.github/workflows/pub.yml` to auto-create GitHub Releases on `v*` tags.

## [2.3.3] - 2026-12-05

- Rewrote `README.md` and updated ReadTheDocs Sphinx documentation (`catalog.rst`, `client.rst`, `exceptions.rst`, `get_series.rst`, `get_series_exp.rst`, `clear_cache.rst`, `save.rst`).
- Fixed Python 3.10 compatibility in `test_packaging_and_runtime.py` (`tomllib` fallback).

## [2.3.2] - 2026-12-05

- Removed `APIKEY_FOLDER` storage altogether; `save()` now writes `EVDS_API_KEY` to `.env`, and `load_env()` searches upward via `find_dotenv(usecwd=True)`.
- Aligned `get_datagroups()` with official EVDS3 spec (`mode=0` and `mode=1&code=<datagroup>`, local `CATEGORY_ID` filtering).
- Added isolated packaging/runtime tests (including no-`pytest` checks) and live EVDS3 integration tests (`@pytest.mark.live`).

## [2.3.1] - 2026-12-05

- Fixed runtime `NameError: name 'pytest' is not defined` in `utils_test.py` when `pytest` is not installed.

## [2.3.0] - 2026-12-05

- Added HTTP `requests.Session` pooling, default `timeout=30.0`, and automatic exponential backoff retries on `429`/`502`/`503`/`504` and transient network timeouts.
- Added validation and aliases for `formulas` (`yoy`, `pct`, `diff`, `ma`, `msum`, ...) and `aggregation` (`mean`, `average`, `total`, `start`, `end`, ...).
- Replaced pickled response caching with UTF-8 JSON cache (`~/.cache/evdspy/json`), dynamic `cache_ttl`, and `logging`.
- Added live series discovery helpers: `get_categories()`, `get_datagroups()`, `search_datagroups()`, and `search_series()`.
- Added reusable stateful `EvdsClient` context manager.
- Moved `pytest` to dev dependencies, fixed EVDS URL double slash, and lazy-loaded legacy CLI/menu exports via PEP 562.

## [2.2.0] - 2026-12-05

- Built-in backward pagination past EVDS's 1,000-row limit (`paginate=True`).
- Consistent `"Tarih"` date column with period-start `Timestamp` parsing (`parse_dates=True`) and flexible date inputs (`"YYYY-MM-DD"`, `"DD-MM-YYYY"`, `datetime.date`).
- Lazy `EVDS_API_KEY` resolution at request time.
- Typed exceptions: `EvdsError`, `EvdsAuthError`, `EvdsEmptyDataError`, `EvdsRequestError`.
- Dedicated metadata-only helper: `get_metadata(codes)`.
- Fixed all pandas 3/4 `inplace=True` deprecation warnings.
- Cleaned up `evdspy/__init__.py` exports (`__all__`) and exposed `evdspy.__version__`.

## [2.1.5] - 2026-12-05

- Validated `frequency` parameter and added aliases/codes 1–8 (`normalize_frequency`).
