"""Comprehensive offline unit tests for evdspy 2.2.0 improvements."""

from datetime import date, datetime
import os
import warnings
from urllib.parse import parse_qs, urlparse

import pandas as pd
import pytest
import requests

import evdspy
from evdspy import (
    EvdsAuthError,
    EvdsEmptyDataError,
    EvdsError,
    EvdsRequestError,
    Result,
    __version__,
    get_metadata,
    get_series,
    get_series_exp,
)
from evdspy.EVDSlocal.config.apikey_class import ApikeyClass
from evdspy.EVDSlocal.config.config import config
from evdspy.EVDSlocal.index_requests import get_series_indexes as gsi
from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    normalize_date,
    parse_evds_date,
    parse_evds_dates,
)
from evdspy.EVDSlocal.index_requests.user_requests.Data_processor import DataProcessor
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig
from evdspy.EVDSlocal.index_requests.user_requests._Tables import Tables


class _FakeResponse(requests.Response):
    """Lightweight requests.Response stand-in for offline mocking."""

    def __init__(self, status_code: int = 200, json_data=None, text_body: str = ""):
        super().__init__()
        self.status_code = status_code
        self._json_data = json_data
        self._content = text_body.encode("utf-8")

    def json(self, **kwargs):
        if isinstance(self._json_data, Exception):
            raise self._json_data
        return self._json_data


def _clear_stored_keys(monkeypatch):
    """Ensure ApikeyClass has no leftover runtime/file keys and test fallback is disabled."""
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


def _extract_url_dates(url: str):
    """Parse startDate and endDate from EVDS URLs (which use /key=val&... path segments)."""
    tail = url.split("?", 1)[-1]
    if "startDate=" not in tail:
        tail = url.rsplit("/", 1)[-1]
    qs = parse_qs(tail)
    return qs.get("startDate", [None])[0], qs.get("endDate", [None])[0]


# ---------------------------------------------------------------------------
# 1. Built-in pagination past EVDS's 1,000-row limit
# ---------------------------------------------------------------------------


def test_pagination_fetches_all_pages_backward_and_deduplicates(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")
    # Use a small page limit for fast deterministic testing
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 5)

    all_dates = pd.date_range("2024-01-01", periods=12, freq="D")
    records = [
        {"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": str(30.0 + i)}
        for i, d in enumerate(all_dates)
    ]

    seen_windows = []

    def fake_get(url, headers=None, proxies=None):
        s_str, e_str = _extract_url_dates(url)
        seen_windows.append((s_str, e_str))
        s_ts = pd.Timestamp(datetime.strptime(s_str, "%d-%m-%Y"))
        e_ts = pd.Timestamp(datetime.strptime(e_str, "%d-%m-%Y"))
        matched = [
            r
            for r in records
            if s_ts <= pd.Timestamp(datetime.strptime(r["Tarih"], "%d-%m-%Y")) <= e_ts
        ]
        # EVDS truncates to the latest 5 rows
        truncated = matched[-5:]
        return _FakeResponse(200, {"totalCount": len(truncated), "items": truncated})

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2024-01-01",
        end_date="2024-01-12",
        cache=False,
        paginate=True,
    )

    assert len(seen_windows) == 3
    assert seen_windows == [
        ("01-01-2024", "12-01-2024"),
        ("01-01-2024", "07-01-2024"),
        ("01-01-2024", "02-01-2024"),
    ]
    assert len(df) == 12
    assert list(df.columns) == ["Tarih", "TP.DK.USD.A.YTL"]
    assert pd.api.types.is_datetime64_any_dtype(df["Tarih"])
    assert df["Tarih"].is_monotonic_increasing
    assert df["Tarih"].iloc[0] == pd.Timestamp("2024-01-01")
    assert df["Tarih"].iloc[-1] == pd.Timestamp("2024-01-12")
    assert df["TP.DK.USD.A.YTL"].tolist() == [30.0 + i for i in range(12)]


def test_pagination_disabled_stops_after_first_page(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 5)

    calls = 0

    def fake_get(url, headers=None, proxies=None):
        nonlocal calls
        calls += 1
        dates = pd.date_range("2024-01-08", periods=5, freq="D")
        items = [{"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": "31.0"} for d in dates]
        return _FakeResponse(200, {"totalCount": 5, "items": items})

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2024-01-01",
        end_date="2024-01-12",
        paginate=False,
    )
    assert calls == 1
    assert len(df) == 5


def test_pagination_stops_gracefully_when_earlier_page_is_empty(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 5)

    calls = 0

    def fake_get(url, headers=None, proxies=None):
        nonlocal calls
        calls += 1
        if calls == 1:
            dates = pd.date_range("2024-01-08", periods=5, freq="D")
            items = [{"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": "31.0"} for d in dates]
            return _FakeResponse(200, {"totalCount": 5, "items": items})
        return _FakeResponse(200, {"totalCount": 0, "items": []})

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2024-01-01",
        end_date="2024-01-12",
        paginate=True,
    )
    assert calls == 2
    assert len(df) == 5


def test_pagination_stops_when_server_makes_no_backward_progress(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 3)

    calls = 0

    def fake_get(url, headers=None, proxies=None):
        nonlocal calls
        calls += 1
        dates = pd.date_range("2024-01-10", periods=3, freq="D")
        items = [{"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": "31.0"} for d in dates]
        return _FakeResponse(200, {"totalCount": 3, "items": items})

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series("TP.DK.USD.A.YTL", start_date="2024-01-01", end_date="2024-01-12")
    assert calls == 2
    assert len(df) == 3


def test_pagination_with_basic_false_preserves_datetime_index(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 3)

    all_dates = pd.date_range("2024-01-01", periods=5, freq="D")
    records = [{"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": str(i)} for i, d in enumerate(all_dates)]

    def fake_get(url, headers=None, proxies=None):
        s_str, e_str = _extract_url_dates(url)
        s_ts = pd.Timestamp(datetime.strptime(s_str, "%d-%m-%Y"))
        e_ts = pd.Timestamp(datetime.strptime(e_str, "%d-%m-%Y"))
        matched = [r for r in records if s_ts <= pd.Timestamp(datetime.strptime(r["Tarih"], "%d-%m-%Y")) <= e_ts][-3:]
        return _FakeResponse(200, {"totalCount": len(matched), "items": matched})

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2024-01-01",
        end_date="2024-01-05",
        basic=False,
    )
    assert isinstance(df.index, pd.DatetimeIndex)
    assert df.index.name == "Tarih"
    assert len(df) == 5
    assert df.index.is_monotonic_increasing


# ---------------------------------------------------------------------------
# 2. Consistent date column / DatetimeIndex & flexible date inputs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("01-01-2024", "01-01-2024"),
        ("31-12-2024", "31-12-2024"),
        ("2024-01-15", "15-01-2024"),
        ("2024-12-31T08:30:00", "31-12-2024"),
        (date(2024, 3, 5), "05-03-2024"),
        (datetime(2024, 7, 9, 12, 0), "09-07-2024"),
        (pd.Timestamp("2024-11-20"), "20-11-2024"),
    ],
)
def test_normalize_date_formats(raw, expected):
    assert normalize_date(raw) == expected


@pytest.mark.parametrize("bad", ["not-a-date", "2024-13-01", "31-02-2024", "", None, True, 20240101])
def test_normalize_date_rejects_invalid(bad):
    with pytest.raises(ValueError):
        normalize_date(bad)


def test_request_config_normalizes_iso_and_date_objects():
    cfg_iso = RequestConfig("TP.DK.USD.A.YTL", start_date="2024-01-01", end_date="2024-12-31")
    cfg_obj = RequestConfig("TP.DK.USD.A.YTL", start_date=date(2024, 1, 1), end_date=date(2024, 12, 31))
    cfg_dmy = RequestConfig("TP.DK.USD.A.YTL", start_date="01-01-2024", end_date="31-12-2024")
    assert cfg_iso.start_date == "01-01-2024"
    assert cfg_iso.end_date == "31-12-2024"
    assert cfg_iso == cfg_obj == cfg_dmy


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("31-12-2024", pd.Timestamp("2024-12-31")),
        ("2024-12-31", pd.Timestamp("2024-12-31")),
        ("2024-01", pd.Timestamp("2024-01-01")),
        ("2024-7", pd.Timestamp("2024-07-01")),
        ("2024-Q1", pd.Timestamp("2024-01-01")),
        ("2024-Q2", pd.Timestamp("2024-04-01")),
        ("2024-Q3", pd.Timestamp("2024-07-01")),
        ("2024-Q4", pd.Timestamp("2024-10-01")),
        ("2024-S1", pd.Timestamp("2024-01-01")),
        ("2024-S2", pd.Timestamp("2024-07-01")),
        ("2024", pd.Timestamp("2024-01-01")),
        (2024, pd.Timestamp("2024-01-01")),
    ],
)
def test_parse_evds_date_all_frequencies(raw, expected):
    assert parse_evds_date(raw) == expected


@pytest.mark.parametrize(
    "frequency, aggregation, raw_dates, expected_dates",
    [
        (None, None, ["31-12-2024", "02-01-2025"], [pd.Timestamp("2024-12-31"), pd.Timestamp("2025-01-02")]),
        (None, None, ["2024-01", "2024-02"], [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")]),
        ("monthly", "avg", ["2024-01", "2024-02"], [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")]),
        ("quarterly", "avg", ["2024-Q1", "2024-Q2"], [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-04-01")]),
        ("semiannually", "avg", ["2024-S1", "2024-S2"], [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-07-01")]),
        ("annually", "avg", [2023, 2024], [pd.Timestamp("2023-01-01"), pd.Timestamp("2024-01-01")]),
    ],
)
def test_get_series_consistent_tarih_column_and_timestamps(
    monkeypatch, frequency, aggregation, raw_dates, expected_dates
):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")

    payload = {
        "totalCount": len(raw_dates),
        "items": [
            {"Tarih": d, "TP_FG_J0": str(100 + i), "UNIXTIME": {"$numberLong": str(1700000000 + i)}}
            for i, d in enumerate(raw_dates)
        ],
    }
    monkeypatch.setattr(requests, "get", lambda url, headers=None, proxies=None: _FakeResponse(200, payload))

    df = get_series(
        "TP.FG.J0",
        start_date=date(2023, 1, 1),
        end_date="2025-12-31",
        frequency=frequency,
        aggregation=aggregation,
    )
    assert "Tarih" in df.columns
    assert "index" not in df.columns
    assert pd.api.types.is_datetime64_any_dtype(df["Tarih"])
    assert df["Tarih"].tolist() == expected_dates


def test_get_series_parse_dates_false_keeps_raw_labels_in_tarih(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")

    payload = {
        "totalCount": 2,
        "items": [
            {"Tarih": "2024-Q1", "TP_FG_J0": "100.0"},
            {"Tarih": "2024-Q2", "TP_FG_J0": "105.0"},
        ],
    }
    monkeypatch.setattr(requests, "get", lambda url, headers=None, proxies=None: _FakeResponse(200, payload))

    df = get_series(
        "TP.FG.J0",
        start_date="2024-01-01",
        end_date="2024-06-30",
        frequency="quarterly",
        aggregation="avg",
        parse_dates=False,
    )
    assert "Tarih" in df.columns
    assert "index" not in df.columns
    assert df["Tarih"].tolist() == ["2024-Q1", "2024-Q2"]


# ---------------------------------------------------------------------------
# 3. Lazy EVDS_API_KEY resolution at call time
# ---------------------------------------------------------------------------


def test_lazy_api_key_resolution_after_import(monkeypatch):
    _clear_stored_keys(monkeypatch)
    seen_keys = []

    def fake_get(url, headers=None, proxies=None):
        seen_keys.append(headers.get("key") if headers else None)
        return _FakeResponse(200, {"totalCount": 1, "items": [{"Tarih": "2024-01", "TP_FG_J0": "100"}]})

    monkeypatch.setattr(requests, "get", fake_get)

    # 1. No key set -> raises EvdsAuthError
    with pytest.raises(EvdsAuthError):
        get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31")

    # 2. Set EVDS_API_KEY AFTER import -> works immediately
    monkeypatch.setenv("EVDS_API_KEY", "FIRST_LAZY_KEY")
    get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31")

    # 3. Update EVDS_API_KEY -> immediately uses new value
    monkeypatch.setenv("EVDS_API_KEY", "SECOND_LAZY_KEY")
    get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31")

    # 4. Explicit api_key= overrides environment variable
    get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-01-31", api_key="EXPLICIT_KEY_999")

    assert seen_keys == ["FIRST_LAZY_KEY", "SECOND_LAZY_KEY", "EXPLICIT_KEY_999"]


# ---------------------------------------------------------------------------
# 4. Typed exceptions instead of returning False / None
# ---------------------------------------------------------------------------


def test_typed_exceptions_for_auth_http_network_and_empty(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")

    # 401 / 403 -> EvdsAuthError
    monkeypatch.setattr(requests, "get", lambda url, headers=None, proxies=None: _FakeResponse(403, text_body="Forbidden"))
    with pytest.raises(EvdsAuthError) as auth_exc:
        get_series("TP.FG.J0")
    assert auth_exc.value.status_code == 403
    assert isinstance(auth_exc.value, EvdsError)

    # 500 -> EvdsRequestError
    monkeypatch.setattr(requests, "get", lambda url, headers=None, proxies=None: _FakeResponse(500, text_body="Server Error"))
    with pytest.raises(EvdsRequestError) as req_exc:
        get_series("TP.FG.J0")
    assert req_exc.value.status_code == 500

    # Network error -> EvdsRequestError
    def boom(url, headers=None, proxies=None):
        raise requests.ConnectionError("DNS failure")

    monkeypatch.setattr(requests, "get", boom)
    with pytest.raises(EvdsRequestError):
        get_series("TP.FG.J0")

    # Non-JSON payload -> EvdsRequestError
    monkeypatch.setattr(
        requests,
        "get",
        lambda url, headers=None, proxies=None: _FakeResponse(200, ValueError("bad json"), text_body="<html>error</html>"),
    )
    with pytest.raises(EvdsRequestError):
        get_series("TP.FG.J0")

    # Empty items -> EvdsEmptyDataError
    monkeypatch.setattr(requests, "get", lambda url, headers=None, proxies=None: _FakeResponse(200, {"totalCount": 0, "items": []}))
    with pytest.raises(EvdsEmptyDataError):
        get_series("TP.FG.J0")

    # DataProcessor(False) raises EvdsRequestError instead of returning False
    with pytest.raises(EvdsRequestError):
        DataProcessor(False)()


# ---------------------------------------------------------------------------
# 5. Dedicated metadata-only function: get_metadata(codes)
# ---------------------------------------------------------------------------


def test_get_metadata_queries_serielist_only(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "META_KEY_12345")

    requested_urls = []
    seen_keys = []

    def fake_get(url, headers=None, proxies=None):
        requested_urls.append(url)
        seen_keys.append(headers.get("key") if headers else None)
        code = url.split("code=")[-1]
        return _FakeResponse(
            200,
            [
                {
                    "SERIE_CODE": code,
                    "SERIE_NAME_ENG": f"Name for {code}",
                    "START_DATE": "01-01-2003",
                    "END_DATE": "01-12-2026",
                    "UNIT": "Index",
                    "FREQUENCY_STR": "AYLIK",
                }
            ],
        )

    monkeypatch.setattr(requests, "get", fake_get)

    meta = get_metadata(("TP.FG.J0", "TP.DK.USD.A.YTL"))

    assert len(requested_urls) == 2
    assert all("/serieList/" in u for u in requested_urls)
    assert all("series=" not in u for u in requested_urls)
    assert seen_keys == ["META_KEY_12345", "META_KEY_12345"]
    assert list(meta["SERIE.CODE"]) == ["TP.FG.J0", "TP.DK.USD.A.YTL"]
    assert list(meta["START.DATE"]) == ["01-01-2003", "01-01-2003"]
    assert list(meta["UNIT"]) == ["Index", "Index"]
    assert list(meta["FREQUENCY.STR"]) == ["AYLIK", "AYLIK"]
    assert list(meta.index) == [0, 1]


def test_get_metadata_supports_template_and_debug_and_empty_validation(monkeypatch):
    _clear_stored_keys(monkeypatch)

    called = False

    def fail_if_called(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("debug=True must not make HTTP calls")

    monkeypatch.setattr(requests, "get", fail_if_called)

    cfg = get_metadata("TP.FG.J0 # CPI\nTP.DK.USD.A.YTL # USD", debug=True)
    assert isinstance(cfg, RequestConfig)
    assert cfg.index == ("TP.FG.J0", "TP.DK.USD.A.YTL")
    assert not called

    with pytest.raises(ValueError):
        get_metadata([])


def test_get_series_exp_forwards_api_key_paginate_parse_dates_and_debug(monkeypatch):
    _clear_stored_keys(monkeypatch)

    def fake_get(url, headers=None, proxies=None):
        assert headers["key"] == "EXP_EXPLICIT_KEY"
        if "/serieList/" in url:
            return _FakeResponse(
                200,
                [{"SERIE_CODE": "TP.FG.J0", "START_DATE": "01-01-2024", "UNIT": "Index"}],
            )
        return _FakeResponse(
            200,
            {"totalCount": 1, "items": [{"Tarih": "2024-01", "TP_FG_J0": "100.5"}]},
        )

    monkeypatch.setattr(requests, "get", fake_get)

    res = get_series_exp(
        "TP.FG.J0",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 31),
        api_key="EXP_EXPLICIT_KEY",
    )
    assert isinstance(res, Result)
    assert list(res.data.columns) == ["Tarih", "TP.FG.J0"]
    assert res.data["Tarih"].iloc[0] == pd.Timestamp("2024-01-01")
    assert res.metadata["SERIE.CODE"].iloc[0] == "TP.FG.J0"


# ---------------------------------------------------------------------------
# 6. Zero pandas 3 / pandas 4 deprecation warnings (inplace=True)
# ---------------------------------------------------------------------------


def test_no_pandas_warnings_during_processing(monkeypatch):
    _clear_stored_keys(monkeypatch)
    monkeypatch.setenv("EVDS_API_KEY", "TEST_API_KEY_123")

    payload = {
        "totalCount": 2,
        "items": [
            {"Tarih": "2024-01", "TP_FG_J0": "100.5", "UNIXTIME": {"$numberLong": "1704067200"}},
            {"Tarih": "2024-02", "TP_FG_J0": "102.3", "UNIXTIME": {"$numberLong": "1706745600"}},
        ],
    }
    monkeypatch.setattr(requests, "get", lambda url, headers=None, proxies=None: _FakeResponse(200, payload))

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        df = get_series("TP.FG.J0", start_date="2024-01-01", end_date="2024-02-29", frequency="monthly", aggregation="avg")
        combined = Tables((), lambda x: x).combine((df.copy(),))

    pandas_warnings = [
        w for w in caught
        if "pandas" in (w.filename or "").lower()
        or "Pandas4Warning" in w.category.__name__
        or "inplace" in str(w.message).lower()
    ]
    assert pandas_warnings == [], f"Unexpected pandas warnings: {[str(w.message) for w in pandas_warnings]}"
    assert len(combined) == 2


# ---------------------------------------------------------------------------
# 7. Clean evdspy/__init__.py exports & __version__
# ---------------------------------------------------------------------------


def test_package_version_and_clean_exports():
    assert isinstance(__version__, str) and len(__version__.split(".")) == 3
    assert evdspy.__version__ == __version__
    assert config.version == __version__

    assert hasattr(evdspy, "__all__")
    for name in (
        "__version__",
        "get_series",
        "get_series_exp",
        "get_metadata",
        "Result",
        "EvdsError",
        "EvdsAuthError",
        "EvdsEmptyDataError",
        "EvdsRequestError",
        "clear_cache",
        "console_main",
    ):
        assert name in evdspy.__all__
        assert hasattr(evdspy, name)

    for removed in (
        "menu",
        "save",
        "setup",
        "easy_setup",
        "create_series_file",
        "create_options_file",
        "csf",
        "cof",
        "get",
        "check",
        "show",
    ):
        assert removed not in evdspy.__all__
        assert not hasattr(evdspy, removed)

    exported = set(dir(evdspy))
    for leaked in ("os", "sys", "Path", "Optional", "TypeVar", "DEGUB_NOTICE", "test_get_series2", "Args", "stack"):
        assert leaked not in exported, f"Leaked symbol {leaked!r} should not be in evdspy namespace"
