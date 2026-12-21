# Changelog

All notable changes to `evdspy` are documented in this file.

## [2.5.5] - 2026-12-21

- **Date range validation before start alignment**: `get_series` / `get_series_exp` now raise `ValueError("start_date must be on or before end_date.")` for inverted ranges before `align_start_date` is applied.

## [2.5.1] - 2026-12-07

- **Restored Streamlit web explorer (`evdspy ui` / `evdspy app`)**: Restored `evdspy/ui/` with `streamlit>=1.68.0` required on Python 3.11+ (while keeping all legacy `.cfg`, terminal `menu()`, `rich`, and pickle-cache removals from `v2.5.0`).
- **Identical `ui` and `app` aliases**: Both `evdspy ui` and `evdspy app` (and `evdspy.ui()` / `evdspy.app()` in Python) launch the exact same Streamlit explorer and accept `--port` plus any extra Streamlit flags.
- **Zero legacy coupling in `evdspy/ui`**: Inlined `.env` saving in `evdspy/ui/helpers.py` and made `evdspy.ui` a callable module so `from evdspy import ui` and `from evdspy.ui import helpers` never shadow each other.

## [2.5.0] - 2026-12-07

- **Pure, zero-side-effect EVDS3 Python SDK**: Focused `evdspy` strictly on being a lightweight, MIT-licensed EVDS3 data & metadata client with zero working-directory side effects.
- **Removed Streamlit web app (`evdspy/ui`), terminal `menu()`, `save()`, and remaining legacy modules**: Interactive UI, Formula Playground, Formula DSL (`evdschat.calc`), saved indicators, and AI + TCMB MCP discovery now live in **[evdschat](https://github.com/SermetPekin/evdschat)** (built on top of `evdspy` + `demetrapy`) to avoid duplicating UI and workflow maintenance. Also deleted remaining legacy pickle-cache (`MyCache`/`EVRequest`), `options_class`, `stats_requests.txt`, and old catalog modules.
- **Dropped `streamlit` and `rich` from runtime dependencies**: Runtime dependencies are now strictly `pandas`, `openpyxl`, `requests`, `python-dotenv`, and `urllib3`.
- **Minimal stdlib-only CLI (`evdspy/cli.py`)**: Replaced the legacy CLI with a tiny `argparse` entry point supporting `evdspy --version`, `evdspy clear-cache`, and `evdspy help`.
- **Ecosystem docs & runtime hygiene tests**: Updated `README.md`, Sphinx docs, and `SKILL.md` to link to `evdschat` and `demetrapy`, and verified all public exports and CLI commands run cleanly without `pytest`, `rich`, or `streamlit` and write zero files to the working directory.

## [2.4.1] - 2026-12-05

- **Python 3.10 install fixed**: Restricted Streamlit dependency to Python 3.11+ (`python_version >= "3.11"`).

## [2.4.0] - 2026-12-05 (not published)

- Removed legacy `config_series.cfg` / `options.cfg` workflow and experimented with a built-in Streamlit UI (`evdspy ui`, now superseded by `evdschat` in v2.5.0).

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
