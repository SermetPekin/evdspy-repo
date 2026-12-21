"""Offline unit tests for evdspy 2.3.0 features."""

from datetime import date, timedelta
import json
import os
import subprocess
import sys
import time

import pandas as pd
import pytest
import requests

import evdspy
from evdspy import (
    EvdsAuthError,
    EvdsClient,
    EvdsEmptyDataError,
    EvdsRequestError,
    __version__,
    get_categories,
    get_datagroups,
    get_metadata,
    get_series,
    search_datagroups,
    search_series,
)
from evdspy.EVDSlocal.config.apikey_class import ApikeyClass
from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    AggregationType,
    Formulas,
    normalize_aggregation,
    normalize_formula,
)
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig
from evdspy.EVDSlocal.index_requests.user_requests.Url_builder import UrlBuilder
from evdspy.EVDSlocal.requests_.json_cache import JsonDiskCache, _is_entry_fresh
from evdspy.EVDSlocal.utils import utils_test


class _FakeResponse(requests.Response):
    def __init__(self, status_code: int = 200, json_data=None, text_body: str = "", headers=None):
        super().__init__()
        self.status_code = status_code
        self._json_data = json_data
        self._content = text_body.encode("utf-8")
        if headers:
            self.headers.update(headers)

    def json(self, **kwargs):
        if isinstance(self._json_data, Exception):
            raise self._json_data
        return self._json_data


def _setup_auth(monkeypatch, key: str = "V230_TEST_API_KEY"):
    monkeypatch.delenv("EVDS_API_KEY", raising=False)
    monkeypatch.setattr("evdspy.EVDSlocal.config.dotenv.load_env", lambda verbose=False: None)
    ak = ApikeyClass()
    monkeypatch.setattr(ak.APIKEYDict.runtime_apikey, "value", False)
    monkeypatch.setattr(ak.APIKEYDict.from_file_apikey, "value", False)
    monkeypatch.setattr(ak.APIKEYDict.from_file_options_api_key, "value", False)
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.user_requests.Api_requester.ApiClassWhileTesting",
        lambda: (lambda: False),
    )
    if key is not None:
        monkeypatch.setenv("EVDS_API_KEY", key)


@pytest.mark.parametrize(
    ("key", "should_skip"),
    [(None, True), ("   ", True), ("short", False), ("long-test-key", False)],
)
def test_live_test_guard_marks_and_skips_without_key(monkeypatch, key, should_skip):
    monkeypatch.setattr(utils_test, "get_api_key", lambda: key)

    @utils_test.skip_if_not_keyvalid
    def example():
        pass

    marks = {mark.name: mark for mark in example.pytestmark}
    assert marks["skipif"].args == (should_skip,)
    assert "live" in marks


def test_github_skip_condition_is_a_boolean():
    assert isinstance(utils_test.skip_if_gthub.mark.args[0], bool)


# ---------------------------------------------------------------------------
# 1. HTTP resilience: Session pooling, timeout, and retries with backoff
# ---------------------------------------------------------------------------


def test_retries_on_429_and_503_then_succeeds(monkeypatch):
    _setup_auth(monkeypatch)
    attempts = 0

    def fake_get(url, headers=None, proxies=None, timeout=None):
        nonlocal attempts
        attempts += 1
        assert timeout == 12.5
        if attempts == 1:
            return _FakeResponse(429, headers={"Retry-After": "0"})
        if attempts == 2:
            return _FakeResponse(503, text_body="Service Unavailable")
        return _FakeResponse(
            200, {"totalCount": 1, "items": [{"Tarih": "2024-01", "TP_FG_J0": "105.0"}]}
        )

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.FG.J0",
        start_date="2024-01-01",
        end_date="2024-01-31",
        timeout=12.5,
        retries=3,
        backoff_factor=0.0,
    )
    assert attempts == 3
    assert df["TP.FG.J0"].iloc[0] == 105.0


def test_retries_on_timeout_exception_and_raises_after_exhaustion(monkeypatch):
    _setup_auth(monkeypatch)
    attempts = 0

    def always_timeout(url, headers=None, proxies=None, timeout=None):
        nonlocal attempts
        attempts += 1
        raise requests.Timeout("timed out")

    monkeypatch.setattr(requests, "get", always_timeout)

    with pytest.raises(EvdsRequestError, match="timed out"):
        get_series("TP.FG.J0", retries=2, backoff_factor=0.0)

    assert attempts == 3  # 1 initial + 2 retries


def test_does_not_retry_non_retryable_status_codes(monkeypatch):
    _setup_auth(monkeypatch)

    for status, exc_type in ((403, EvdsAuthError), (404, EvdsRequestError), (500, EvdsRequestError)):
        attempts = 0

        def fake_get(url, headers=None, proxies=None, _s=status):
            nonlocal attempts
            attempts += 1
            return _FakeResponse(_s, text_body="fail")

        monkeypatch.setattr(requests, "get", fake_get)
        with pytest.raises(exc_type):
            get_series("TP.FG.J0", retries=3, backoff_factor=0.0)
        assert attempts == 1


# ---------------------------------------------------------------------------
# 2. Validation & aliases for formulas, aggregation, and index
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("avg", "avg"),
        ("Mean", "avg"),
        ("AVERAGE", "avg"),
        ("min", "min"),
        ("minimum", "min"),
        ("max", "max"),
        ("maximum", "max"),
        ("first", "first"),
        ("start", "first"),
        ("open", "first"),
        ("last", "last"),
        ("end", "last"),
        ("close", "last"),
        ("sum", "sum"),
        ("total", "sum"),
        (AggregationType.avg, "avg"),
        (None, None),
    ],
)
def test_normalize_aggregation_aliases(raw, expected):
    assert normalize_aggregation(raw) == expected


@pytest.mark.parametrize("bad", ["median", "avgg", "", 1, True])
def test_normalize_aggregation_rejects_invalid(bad):
    with pytest.raises(ValueError):
        normalize_aggregation(bad)


@pytest.mark.parametrize(
    "raw, expected",
    [
        (0, 0),
        ("level", 0),
        ("raw", 0),
        ("pct", 1),
        ("percentage_change", 1),
        ("MoM", 1),
        ("diff", 2),
        ("difference", 2),
        ("yoy", 3),
        ("year_to_year_percent_change", 3),
        ("3", 3),
        ("yoy_diff", 4),
        ("ytd_pct", 5),
        ("ytd_diff", 6),
        ("ma", 7),
        ("moving_average", 7),
        ("msum", 8),
        ("moving_sum", 8),
        (Formulas.year_to_year_percent_change, 3),
        (None, None),
    ],
)
def test_normalize_formula_aliases(raw, expected):
    assert normalize_formula(raw) == expected


@pytest.mark.parametrize("bad", ["bogus", "", -1, 9, "10", True])
def test_normalize_formula_rejects_invalid(bad):
    with pytest.raises(ValueError):
        normalize_formula(bad)


def test_request_config_broadcasts_and_validates_cleanly():
    cfg_alias = RequestConfig(
        ("TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"),
        frequency="month",
        formulas="yoy",
        aggregation="mean",
    )
    cfg_canonical = RequestConfig(
        ("TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"),
        frequency="monthly",
        formulas=3,
        aggregation=("avg",),
    )
    assert cfg_alias == cfg_canonical
    assert cfg_alias.formulas == (3, 3)
    assert cfg_alias.aggregation == ("avg", "avg")

    # Verify URL has no double slash
    url = UrlBuilder(cfg_alias).url
    assert "igmevdsms-dis/series=" in url
    assert "igmevdsms-dis//series=" not in url

    # Length mismatch raises ValueError (not AssertionError)
    with pytest.raises(ValueError, match="aggregation length"):
        RequestConfig(("TP.A", "TP.B", "TP.C"), aggregation=("avg", "min"))

    with pytest.raises(ValueError, match="formulas length"):
        RequestConfig(("TP.A", "TP.B", "TP.C"), formulas=(0, 3))

    # Empty index raises ValueError
    with pytest.raises(ValueError):
        RequestConfig("")
    with pytest.raises(ValueError):
        RequestConfig([])


# ---------------------------------------------------------------------------
# 3. JSON disk cache with live TTL & silent logging
# ---------------------------------------------------------------------------


def test_json_cache_ttl_and_silent_hits(monkeypatch, tmp_path, capsys):
    _setup_auth(monkeypatch)
    cache = JsonDiskCache(cache_dir=tmp_path / "json")
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.user_requests.Api_requester.get_json_cache",
        lambda: cache,
    )

    calls = 0

    def fake_get(url, headers=None, proxies=None):
        nonlocal calls
        calls += 1
        return _FakeResponse(
            200,
            {"totalCount": 1, "items": [{"Tarih": "2024-01", "TP_FG_J0": "111.0"}]},
        )

    monkeypatch.setattr(requests, "get", fake_get)

    df1 = get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31", cache=True, cache_ttl=timedelta(minutes=5))
    df2 = get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31", cache=True, cache_ttl=timedelta(minutes=5))

    assert calls == 1
    assert df1.equals(df2)
    # Must be silent (no <CacheFound> / Requesting... stdout noise)
    assert capsys.readouterr().out == ""

    # Stored as readable JSON (not pickle)
    files = list((tmp_path / "json").glob("*.json"))
    assert len(files) == 1
    raw = json.loads(files[0].read_text(encoding="utf-8"))
    assert "ts" in raw and "data" in raw

    # Expired TTL misses cache and re-fetches
    df3 = get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31", cache=True, cache_ttl="nocache")
    assert calls == 2
    assert df3["TP.FG.J0"].iloc[0] == 111.0


def test_cache_ttl_freshness_logic():
    now = 1_700_000_000.0
    assert _is_entry_fresh(now - 10, 60, now=now) is True
    assert _is_entry_fresh(now - 61, 60, now=now) is False
    assert _is_entry_fresh(now - 10, timedelta(seconds=30), now=now) is True
    assert _is_entry_fresh(now - 31, timedelta(seconds=30), now=now) is False
    assert _is_entry_fresh(now - 1, "nocache", now=now) is False
    with pytest.raises(ValueError):
        _is_entry_fresh(now, "weekly")


# ---------------------------------------------------------------------------
# 4. Series discovery: get_categories, get_datagroups, search_datagroups, search_series
# ---------------------------------------------------------------------------


def test_catalog_categories_datagroups_and_search(monkeypatch):
    _setup_auth(monkeypatch)
    seen_urls = []

    def fake_get(url, headers=None, proxies=None):
        seen_urls.append(url)
        if "/categories/" in url:
            return _FakeResponse(
                200,
                [
                    {"CATEGORY_ID": 10.0, "UST_CATEGORY_ID": -1, "TOPIC_TITLE_ENG": "Expectations", "TOPIC_TITLE_TR": "Beklentiler"},
                    {"CATEGORY_ID": 1001.0, "UST_CATEGORY_ID": 10, "TOPIC_TITLE_ENG": "Market Statistics", "TOPIC_TITLE_TR": "Piyasa Verileri"},
                    {"CATEGORY_ID": 1002.0, "UST_CATEGORY_ID": 10, "TOPIC_TITLE_ENG": "Exchange Rates", "TOPIC_TITLE_TR": "Kurlar"},
                ],
            )
        if "/datagroups/mode=0" in url:
            return _FakeResponse(
                200,
                [
                    {"DATAGROUP_CODE": "bie_tukfiy2025", "CATEGORY_ID": 1001.0, "DATAGROUP_NAME_ENG": "Consumer Price Index (2025=100)", "DATAGROUP_NAME": "TÜFE"},
                    {"DATAGROUP_CODE": "bie_dkdovytl", "CATEGORY_ID": 1002.0, "DATAGROUP_NAME_ENG": "Exchange Rates (TRY)", "DATAGROUP_NAME": "Döviz Kurları"},
                ],
            )
        if "/datagroups/mode=1&code=bie_dkdovytl" in url:
            return _FakeResponse(
                200,
                [
                    {"DATAGROUP_CODE": "bie_dkdovytl", "CATEGORY_ID": 1002.0, "DATAGROUP_NAME_ENG": "Exchange Rates (TRY)", "BIRIMI_EN": "TRY"},
                ],
            )
        if "/serieList/type=json&code=bie_tukfiy2025" in url:
            return _FakeResponse(
                200,
                [
                    {"SERIE_CODE": "TP.TUKFIY2025.GENEL", "SERIE_NAME_ENG": "General Consumer Price Index", "DATAGROUP_CODE": "bie_tukfiy2025"},
                    {"SERIE_CODE": "TP.TUKFIY2025.GIDA", "SERIE_NAME_ENG": "Food and Non-Alcoholic Beverages", "DATAGROUP_CODE": "bie_tukfiy2025"},
                ],
            )
        if "/serieList/type=json&code=bie_dkdovytl" in url:
            return _FakeResponse(
                200,
                [
                    {"SERIE_CODE": "TP.DK.USD.A.YTL", "SERIE_NAME_ENG": "USD Buying Rate", "DATAGROUP_CODE": "bie_dkdovytl"},
                    {"SERIE_CODE": "TP.DK.EUR.A.YTL", "SERIE_NAME_ENG": "EUR Buying Rate", "DATAGROUP_CODE": "bie_dkdovytl"},
                ],
            )
        return _FakeResponse(404, text_body="Not found")

    monkeypatch.setattr(requests, "get", fake_get)

    cats = get_categories(cache=False)
    assert len(cats) == 3

    # EVDS3 mode=0 filtered locally by leaf CATEGORY_ID (int, float, or str all match 1002.0)
    dgs_cat = get_datagroups(category_id=1002, cache=False)
    assert list(dgs_cat["DATAGROUP_CODE"]) == ["bie_dkdovytl"]

    # EVDS3 parent CATEGORY_ID (10) automatically expands descendant subcategories (1001, 1002)
    dgs_parent = get_datagroups(category_id=10, cache=False)
    assert set(dgs_parent["DATAGROUP_CODE"]) == {"bie_tukfiy2025", "bie_dkdovytl"}

    # EVDS3 mode=1 single datagroup lookup
    dg_single = get_datagroups(datagroup="bie_dkdovytl", cache=False)
    assert list(dg_single["DATAGROUP_CODE"]) == ["bie_dkdovytl"]
    assert dg_single["BIRIMI_EN"].iloc[0] == "TRY"

    matched_dg = search_datagroups("consumer price", cache=False)
    assert list(matched_dg["DATAGROUP_CODE"]) == ["bie_tukfiy2025"]

    # Direct datagroup search
    usd = search_series("usd", datagroup="bie_dkdovytl", cache=False)
    assert list(usd["SERIE_CODE"]) == ["TP.DK.USD.A.YTL"]

    # Auto-discovery across datagroups
    cpi = search_series("consumer price", cache=False)
    assert list(cpi["SERIE_CODE"]) == ["TP.TUKFIY2025.GENEL"]

    # No match returns clean empty DataFrame
    none_found = search_series("nonexistent_xyz_keyword", cache=False)
    assert isinstance(none_found, pd.DataFrame) and none_found.empty


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("IŞIK", ["upper", "lower"]),
        ("ışık", ["upper", "lower"]),
        ("KÜÇÜK", ["upper", "lower"]),
        ("i\u0307statistik", ["upper", "lower"]),
        ("İSTATİSTİK küçük", ["upper", "lower"]),
        ("ARI", ["dotted", "dotless"]),
        ("kucuk", []),
        ("zebra", ["plain"]),
    ],
)
def test_catalog_search_turkish_casing(monkeypatch, query, expected):
    names = [
        ("upper", "IŞIK KÜÇÜK İSTATİSTİK"),
        ("lower", "ışık küçük istatistik"),
        ("dotted", "ari"),
        ("dotless", "arı"),
        ("marked", "z\u0307ebra"),
        ("plain", "zebra"),
    ]
    groups = pd.DataFrame(
        [{"DATAGROUP_CODE": code, "DATAGROUP_NAME": name} for code, name in names]
    )
    series = [
        {"SERIE_CODE": code, "SERIE_NAME": name} for code, name in names
    ]
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.catalog.get_datagroups",
        lambda **kwargs: groups,
    )
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.catalog._fetch_catalog_json",
        lambda *args, **kwargs: series,
    )

    assert search_datagroups(query)["DATAGROUP_CODE"].tolist() == expected
    assert search_series(query, datagroup="test")["SERIE_CODE"].tolist() == expected


def test_catalog_search_turkish_casing_in_automatic_discovery(monkeypatch):
    groups = pd.DataFrame(
        [{"DATAGROUP_CODE": "test", "DATAGROUP_NAME": "ışık"}]
    )
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.catalog.get_datagroups",
        lambda **kwargs: groups,
    )
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.catalog._fetch_catalog_json",
        lambda *args, **kwargs: [{"SERIE_CODE": "test", "SERIE_NAME": "ışık"}],
    )

    assert search_series("IŞIK")["SERIE_CODE"].tolist() == ["test"]


# ---------------------------------------------------------------------------
# 5. EvdsClient stateful wrapper & shared session
# ---------------------------------------------------------------------------


def test_evds_client_shares_session_and_applies_defaults():
    calls = []

    class _MockSession(requests.Session):
        def __init__(self):
            super().__init__()
            self.closed = False

        def get(self, url, **kwargs):
            calls.append((url, kwargs))
            if "/serieList/" in url:
                return _FakeResponse(200, [{"SERIE_CODE": "TP.FG.J0", "UNIT": "Index"}])
            if "/categories/" in url:
                return _FakeResponse(200, [{"CATEGORY_ID": "1", "TOPIC_TITLE_ENG": "Prices"}])
            return _FakeResponse(
                200,
                {"totalCount": 1, "items": [{"Tarih": "2024-01", "TP_FG_J0": "123.4"}]},
            )

        def close(self):
            self.closed = True
            super().close()

    ext_session = _MockSession()
    with EvdsClient(
        api_key="CLIENT_KEY_123",
        timeout=15.0,
        retries=1,
        backoff_factor=0.0,
        cache=False,
        session=ext_session,
    ) as client:
        df = client.get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31")
        meta = client.get_metadata("TP.FG.J0")
        cats = client.get_categories(cache=False)

    # Externally supplied session is NOT closed by client context manager
    assert ext_session.closed is False
    assert len(calls) == 3
    assert all(kw["headers"]["key"] == "CLIENT_KEY_123" for _, kw in calls)
    assert all(kw["timeout"] == 15.0 for _, kw in calls)
    assert df["TP.FG.J0"].iloc[0] == 123.4
    assert meta["SERIE.CODE"].iloc[0] == "TP.FG.J0"
    assert cats["CATEGORY_ID"].iloc[0] == "1"


# ---------------------------------------------------------------------------
# 6. Lazy CLI imports & version 2.3.0
# ---------------------------------------------------------------------------


def test_clean_library_exports_without_pytest_or_rich():
    assert isinstance(__version__, str) and __version__.startswith("2.")
    for sym in ("EvdsClient", "get_categories", "get_datagroups", "search_datagroups", "search_series"):
        assert sym in evdspy.__all__
        assert hasattr(evdspy, sym)

    with pytest.raises(AttributeError):
        getattr(evdspy, "definitely_not_an_evdspy_attr")

    # Verify fresh `from evdspy import ...` works WITHOUT pytest OR rich installed.
    proc = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "import sys; sys.modules['pytest'] = None; sys.modules['rich'] = None; "
                "from evdspy import get_series, get_series_exp, get_metadata, EvdsClient, console_main; "
                "assert callable(console_main)"
            ),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"stderr: {proc.stderr}"


def test_parent_dotenv_loading(monkeypatch, tmp_path):
    """Verify parent `.env` discovery works from a nested subdirectory."""
    (tmp_path / ".env").write_text("EVDS_API_KEY=PARENT_DOTENV_KEY\n", encoding="utf-8")
    subdir = tmp_path / "sub" / "nested"
    subdir.mkdir(parents=True)
    monkeypatch.chdir(subdir)
    monkeypatch.delenv("EVDS_API_KEY", raising=False)

    from evdspy.EVDSlocal.config.dotenv import load_env

    load_env()
    assert os.environ.get("EVDS_API_KEY") == "PARENT_DOTENV_KEY"


@pytest.mark.parametrize(
    "raw_date, freq, expected",
    [
        ("2024-03-17", "monthly", "01-03-2024"),
        ("2024-05-15", "quarterly", "01-04-2024"),
        ("2024-11-29", "quarter", "01-10-2024"),
        ("2024-03-10", "semiannually", "01-01-2024"),
        ("2024-09-20", "half-yearly", "01-07-2024"),
        ("2024-06-05", "yearly", "01-01-2024"),
        ("2024-06-05", "daily", "05-06-2024"),
        ("2024-06-05", "weekly", "05-06-2024"),
        ("2024-06-05", None, "05-06-2024"),
    ],
)
def test_align_date_to_frequency_start(raw_date, freq, expected):
    from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
        align_date_to_frequency_start,
    )

    assert align_date_to_frequency_start(raw_date, freq) == expected


def test_get_series_align_start_date_and_warning(caplog):
    # With align_start_date=True: snaps 2024-05-15 quarterly -> 01-04-2024
    cfg = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2024-05-15",
        frequency="quarterly",
        align_start_date=True,
        debug=True,
    )
    assert cfg.start_date == "01-04-2024"

    # With align_start_date=False: preserves 15-05-2024 and logs helpful warning
    with caplog.at_level("WARNING", logger="evdspy.request"):
        cfg_raw = get_series(
            "TP.DK.USD.A.YTL",
            start_date="2024-05-15",
            frequency="quarterly",
            align_start_date=False,
            debug=True,
        )
    assert cfg_raw.start_date == "15-05-2024"
    assert any("align_start_date=True" in rec.message for rec in caplog.records)


@pytest.mark.parametrize(
    "start, end, frequency",
    [
        ("2024-02-29", "2024-02-01", "monthly"),
        ("20-03-2024", "12-03-2024", "monthly"),
        (date(2024, 5, 15), "2024-04-15", "quarterly"),
        ("2024-06-30", date(2024, 1, 1), "semiannually"),
        ("2024-12-31", "2024-01-01", "annually"),
        ("2025-01-01", "2024-12-31", "daily"),
    ],
)
@pytest.mark.parametrize("align", [True, False])
def test_get_series_rejects_inverted_dates_before_alignment(start, end, frequency, align):
    with pytest.raises(ValueError, match="start_date.*end_date"):
        get_series(
            "TP.DK.USD.A.YTL",
            start_date=start,
            end_date=end,
            frequency=frequency,
            align_start_date=align,
            debug=True,
        )


@pytest.mark.parametrize(
    "start, end, frequency, expected_start",
    [
        ("2024-02-29", "2024-02-29", "monthly", "01-02-2024"),
        ("2024-03-12", "2024-03-20", "monthly", "01-03-2024"),
        ("2024-05-15", "2024-06-01", "quarterly", "01-04-2024"),
        ("2024-12-31", "2025-01-01", "annually", "01-01-2024"),
        ("2024-03-12", "2024-03-12", "daily", "12-03-2024"),
    ],
)
def test_get_series_aligns_valid_date_ranges(start, end, frequency, expected_start):
    cfg = get_series(
        "TP.DK.USD.A.YTL",
        start_date=start,
        end_date=end,
        frequency=frequency,
        align_start_date=True,
        debug=True,
    )
    assert cfg.start_date == expected_start
    assert cfg.end_date == pd.Timestamp(end).strftime("%d-%m-%Y")


def test_get_series_rejects_inverted_default_dates(monkeypatch):
    monkeypatch.setenv("START_DATE", "2024-03-20")
    monkeypatch.setenv("END_DATE", "2024-03-12")
    with pytest.raises(ValueError, match="start_date.*end_date"):
        get_series("TP.DK.USD.A.YTL", frequency="monthly", align_start_date=True)


def test_result_rename_columns_eng_tr_formula_and_duplicates():
    from evdspy import Result

    data = pd.DataFrame(
        {
            "Tarih": pd.to_datetime(["2024-01-01", "2024-02-01"]),
            "TP.A": [1.0, 2.0],
            "TP.B-3": [3.0, 4.0],
            "TP.C": [5.0, 6.0],
            "TP.D": [7.0, 8.0],
        }
    )
    meta = pd.DataFrame(
        {
            "SERIE.CODE": ["TP.A", "TP.B", "TP.C", "TP.D"],
            "SERIE.NAME.ENG": ["USD Rate", "CPI Index", "Shared Name", "Shared Name"],
            "SERIE.NAME": ["Dolar Kuru", "TÜFE Endeksi", "Ortak Ad", "Ortak Ad"],
        }
    )
    res = Result(data=data, metadata=meta, write=lambda fn: None)

    eng = res.rename_columns(lang="eng")
    assert list(eng.columns) == [
        "Tarih",
        "USD Rate",
        "CPI Index (-3)",
        "Shared Name [TP.C]",
        "Shared Name [TP.D]",
    ]
    # Original unchanged when inplace=False
    assert list(res.data.columns) == ["Tarih", "TP.A", "TP.B-3", "TP.C", "TP.D"]

    tr = res.rename_columns(lang="tr", inplace=True)
    assert list(res.data.columns) == [
        "Tarih",
        "Dolar Kuru",
        "TÜFE Endeksi (-3)",
        "Ortak Ad [TP.C]",
        "Ortak Ad [TP.D]",
    ]
    assert tr is res.data

    with pytest.raises(ValueError):
        res.rename_columns(lang="de")


def test_minimal_cli_commands(capsys):
    from evdspy import console_main

    assert console_main(["version"]) == 0
    assert __version__ in capsys.readouterr().out

    assert console_main(["help"]) == 0
    out = capsys.readouterr().out
    assert "evdschat" in out
    assert "clear-cache" in out
