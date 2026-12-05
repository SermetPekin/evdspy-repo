"""Multi-frequency and edge-case offline tests for evdspy 2.2.0."""

from datetime import date, datetime
import warnings
from urllib.parse import parse_qs

import numpy as np
import pandas as pd
import pytest
import requests

from evdspy import (
    EvdsAuthError,
    EvdsEmptyDataError,
    EvdsRequestError,
    Result,
    get_metadata,
    get_series,
    get_series_exp,
)
from evdspy.EVDSlocal.config.apikey_class import ApikeyClass
from evdspy.EVDSlocal.index_requests import get_series_indexes as gsi
from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import (
    normalize_date,
    parse_evds_date,
    parse_evds_dates,
)
from evdspy.EVDSlocal.index_requests.user_requests.Request_config import RequestConfig


class _FakeResponse(requests.Response):
    def __init__(self, status_code: int = 200, json_data=None, text_body: str = ""):
        super().__init__()
        self.status_code = status_code
        self._json_data = json_data
        self._content = text_body.encode("utf-8")

    def json(self, **kwargs):
        if isinstance(self._json_data, Exception):
            raise self._json_data
        return self._json_data


def _setup_clean_auth(monkeypatch, api_key: str = "MULTI_FREQ_TEST_KEY"):
    monkeypatch.delenv("EVDS_API_KEY", raising=False)
    monkeypatch.setattr("evdspy.EVDSlocal.config.dotenv.load_env", lambda verbose=False: None)
    monkeypatch.setattr(
        "evdspy.EVDSlocal.initial_setup.api_key_save.get_api_key_from_file_improved",
        lambda: False,
    )
    ak = ApikeyClass()
    monkeypatch.setattr(ak.APIKEYDict.runtime_apikey, "value", False)
    monkeypatch.setattr(ak.APIKEYDict.from_file_apikey, "value", False)
    monkeypatch.setattr(ak.APIKEYDict.from_file_options_api_key, "value", False)
    monkeypatch.setattr(
        "evdspy.EVDSlocal.index_requests.user_requests.Api_requester.ApiClassWhileTesting",
        lambda: (lambda: False),
    )
    if api_key is not None:
        monkeypatch.setenv("EVDS_API_KEY", api_key)


def _extract_url_dates(url: str):
    tail = url.split("?", 1)[-1]
    if "startDate=" not in tail:
        tail = url.rsplit("/", 1)[-1]
    qs = parse_qs(tail)
    return qs.get("startDate", [None])[0], qs.get("endDate", [None])[0]


# ---------------------------------------------------------------------------
# 1. All 8 EVDS frequencies + aliases + numeric codes (basic=True & basic=False)
# ---------------------------------------------------------------------------


ALL_FREQUENCY_CASES = [
    pytest.param(
        "daily",
        "day",
        1,
        None,
        ["28-02-2024", "29-02-2024", "01-03-2024"],
        [pd.Timestamp("2024-02-28"), pd.Timestamp("2024-02-29"), pd.Timestamp("2024-03-01")],
        id="daily-leap-year",
    ),
    pytest.param(
        "business",
        "business day",
        2,
        "last",
        ["05-01-2024", "08-01-2024", "09-01-2024"],
        [pd.Timestamp("2024-01-05"), pd.Timestamp("2024-01-08"), pd.Timestamp("2024-01-09")],
        id="business-weekend-skip",
    ),
    pytest.param(
        "weekly",
        "week",
        3,
        "avg",
        ["29-12-2023", "05-01-2024", "12-01-2024"],
        [pd.Timestamp("2023-12-29"), pd.Timestamp("2024-01-05"), pd.Timestamp("2024-01-12")],
        id="weekly-year-boundary",
    ),
    pytest.param(
        "semimonthly",
        "semi-monthly",
        4,
        "avg",
        ["15-01-2024", "31-01-2024", "15-02-2024", "29-02-2024"],
        [
            pd.Timestamp("2024-01-15"),
            pd.Timestamp("2024-01-31"),
            pd.Timestamp("2024-02-15"),
            pd.Timestamp("2024-02-29"),
        ],
        id="semimonthly-leap-feb",
    ),
    pytest.param(
        "monthly",
        "month",
        5,
        "avg",
        ["2023-12", "2024-01", "2024-2"],
        [pd.Timestamp("2023-12-01"), pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")],
        id="monthly-year-rollover",
    ),
    pytest.param(
        "quarterly",
        "quarter",
        6,
        "last",
        ["2023-Q4", "2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4"],
        [
            pd.Timestamp("2023-10-01"),
            pd.Timestamp("2024-01-01"),
            pd.Timestamp("2024-04-01"),
            pd.Timestamp("2024-07-01"),
            pd.Timestamp("2024-10-01"),
        ],
        id="quarterly-full-year",
    ),
    pytest.param(
        "semiannually",
        "half-yearly",
        7,
        "avg",
        ["2023-S2", "2024-S1", "2024-S2"],
        [pd.Timestamp("2023-07-01"), pd.Timestamp("2024-01-01"), pd.Timestamp("2024-07-01")],
        id="semiannually",
    ),
    pytest.param(
        "annually",
        "yearly",
        8,
        "avg",
        [2022, "2023", 2024],
        [pd.Timestamp("2022-01-01"), pd.Timestamp("2023-01-01"), pd.Timestamp("2024-01-01")],
        id="annually-int-and-str",
    ),
]


@pytest.mark.parametrize(
    "canonical, alias, code, agg, raw_dates, expected_ts",
    ALL_FREQUENCY_CASES,
)
@pytest.mark.parametrize("basic", [True, False])
def test_all_eight_frequencies_with_aliases_and_codes(
    monkeypatch, canonical, alias, code, agg, raw_dates, expected_ts, basic
):
    _setup_clean_auth(monkeypatch)

    seen_urls = []

    def fake_get(url, headers=None, proxies=None):
        seen_urls.append(url)
        items = []
        for i, d in enumerate(raw_dates):
            row = {
                "Tarih": d,
                "TP_TEST_SER": str(10.5 + i),
                "UNIXTIME": {"$numberLong": str(1700000000 + i)},
            }
            if canonical == "weekly":
                row["YEARWEEK"] = f"2024-{i + 1:02d}"
            items.append(row)
        return _FakeResponse(200, {"totalCount": len(items), "items": items})

    monkeypatch.setattr(requests, "get", fake_get)

    for freq_input in (canonical, alias, code):
        df = get_series(
            "TP.TEST.SER",
            start_date=date(2022, 1, 1),
            end_date="2025-12-31",
            frequency=freq_input,
            aggregation=agg,
            basic=basic,
        )
        assert f"&frequency={code}" in seen_urls[-1]
        assert "index" not in df.columns
        assert "UNIXTIME" not in df.columns
        if canonical == "weekly":
            assert "YEARWEEK" in df.columns
        assert df["TP.TEST.SER"].dtype == float

        if basic:
            assert "Tarih" in df.columns
            assert "Tarih_string" not in df.columns
            assert pd.api.types.is_datetime64_any_dtype(df["Tarih"])
            assert df["Tarih"].tolist() == expected_ts
        else:
            assert isinstance(df.index, pd.DatetimeIndex)
            assert df.index.name == "Tarih"
            assert df.index.tolist() == expected_ts


# ---------------------------------------------------------------------------
# 2. Pagination across different frequencies (weekly, business, monthly, quarterly, annual)
# ---------------------------------------------------------------------------


def _make_paginated_server(records, page_limit, overlap=0):
    """Return a fake requests.get handler that truncates to the latest `page_limit` rows."""
    seen_windows = []

    def fake_get(url, headers=None, proxies=None):
        s_str, e_str = _extract_url_dates(url)
        seen_windows.append((s_str, e_str))
        s_ts = pd.Timestamp(datetime.strptime(s_str, "%d-%m-%Y"))
        e_ts = pd.Timestamp(datetime.strptime(e_str, "%d-%m-%Y"))

        matched = [r for r in records if s_ts <= parse_evds_date(r["Tarih"]) <= e_ts]
        if not matched:
            return _FakeResponse(200, {"totalCount": 0, "items": []})

        page = matched[-page_limit:]
        if overlap and len(seen_windows) > 1:
            # Simulate a server returning 1 extra boundary record on subsequent pages
            idx = records.index(page[-1])
            if idx + 1 < len(records):
                page = page + [records[idx + 1]]
        return _FakeResponse(200, {"totalCount": len(page), "items": page})

    return fake_get, seen_windows


def test_pagination_weekly_with_yearweek_and_overlap(monkeypatch):
    _setup_clean_auth(monkeypatch)
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 4)

    fridays = pd.date_range("2023-11-03", periods=11, freq="W-FRI")
    records = [
        {
            "Tarih": d.strftime("%d-%m-%Y"),
            "YEARWEEK": f"{d.isocalendar().year}-{d.isocalendar().week:02d}",
            "TP_AB_TOPLAM": str(120000 + i * 100),
        }
        for i, d in enumerate(fridays)
    ]

    fake_get, seen_windows = _make_paginated_server(records, page_limit=4, overlap=1)
    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.AB.TOPLAM",
        start_date="2023-11-01",
        end_date="2024-02-01",
        frequency="weekly",
    )

    # Page 3 has 3 rows + 1 overlap = 4 (hits limit), with earliest 2023-11-03 > 2023-11-01,
    # triggering a 4th probe (01-11-2023..02-11-2023) that returns empty and stops cleanly.
    assert seen_windows == [
        ("01-11-2023", "01-02-2024"),
        ("01-11-2023", "21-12-2023"),
        ("01-11-2023", "23-11-2023"),
        ("01-11-2023", "02-11-2023"),
    ]
    assert len(df) == 11
    assert list(df["Tarih"]) == list(fridays)
    assert df["Tarih"].is_monotonic_increasing
    assert df["Tarih"].is_unique
    assert "YEARWEEK" in df.columns
    assert df["TP.AB.TOPLAM"].tolist() == [120000.0 + i * 100 for i in range(11)]


def test_pagination_business_days_across_weekends(monkeypatch):
    _setup_clean_auth(monkeypatch)
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 5)

    bdays = pd.bdate_range("2024-01-02", periods=13)
    records = [
        {"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": str(30.0 + i * 0.1)}
        for i, d in enumerate(bdays)
    ]

    fake_get, seen_windows = _make_paginated_server(records, page_limit=5)
    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date=date(2024, 1, 1),
        end_date=date(2024, 1, 31),
        frequency="business",
    )

    assert len(seen_windows) == 3
    assert len(df) == 13
    assert df["Tarih"].tolist() == list(bdays)
    assert df["Tarih"].is_monotonic_increasing


def test_pagination_monthly_and_quarterly_and_annual(monkeypatch):
    _setup_clean_auth(monkeypatch)
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 3)

    # Monthly (8 months -> 3 pages)
    months = [f"2024-{m:02d}" for m in range(1, 9)]
    m_records = [{"Tarih": m, "TP_FG_J0": str(100 + i)} for i, m in enumerate(months)]
    fake_get, m_windows = _make_paginated_server(m_records, page_limit=3)
    monkeypatch.setattr(requests, "get", fake_get)

    df_m = get_series(
        "TP.FG.J0",
        start_date="2024-01-01",
        end_date="2024-08-31",
        frequency="monthly",
        aggregation="avg",
    )
    assert len(m_windows) == 3
    assert len(df_m) == 8
    assert df_m["Tarih"].tolist() == [pd.Timestamp(f"2024-{m:02d}-01") for m in range(1, 9)]

    # Quarterly (7 quarters across 2 years -> 3 pages)
    quarters = ["2023-Q1", "2023-Q2", "2023-Q3", "2023-Q4", "2024-Q1", "2024-Q2", "2024-Q3"]
    q_records = [{"Tarih": q, "TP_GSYIH": str(1000 + i)} for i, q in enumerate(quarters)]
    fake_get, q_windows = _make_paginated_server(q_records, page_limit=3)
    monkeypatch.setattr(requests, "get", fake_get)

    df_q = get_series(
        "TP.GSYIH",
        start_date="2023-01-01",
        end_date="2024-09-30",
        frequency="quarterly",
        aggregation="sum",
    )
    assert len(q_windows) == 3
    assert len(df_q) == 7
    assert df_q["Tarih"].is_monotonic_increasing
    assert df_q["Tarih"].iloc[0] == pd.Timestamp("2023-01-01")
    assert df_q["Tarih"].iloc[-1] == pd.Timestamp("2024-07-01")

    # Annual (7 integer years -> 3 pages)
    years = list(range(2018, 2025))
    y_records = [{"Tarih": y, "TP_ANNUAL": str(y)} for y in years]
    fake_get, y_windows = _make_paginated_server(y_records, page_limit=3)
    monkeypatch.setattr(requests, "get", fake_get)

    df_y = get_series(
        "TP.ANNUAL",
        start_date="2018-01-01",
        end_date="2024-12-31",
        frequency="yearly",
        aggregation="avg",
    )
    assert len(y_windows) == 3
    assert len(df_y) == 7
    assert df_y["Tarih"].tolist() == [pd.Timestamp(f"{y}-01-01") for y in years]


def test_pagination_parse_dates_false_sorts_chronologically_not_lexicographically(monkeypatch):
    """DD-MM-YYYY strings like '01-02-2024' must sort AFTER '31-01-2024' even with parse_dates=False."""
    _setup_clean_auth(monkeypatch)
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 3)

    dates = pd.date_range("2023-12-30", periods=7, freq="D")
    # 30-12-2023, 31-12-2023, 01-01-2024, 02-01-2024, 03-01-2024, 04-01-2024, 05-01-2024
    records = [{"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": str(i)} for i, d in enumerate(dates)]
    fake_get, seen_windows = _make_paginated_server(records, page_limit=3)
    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2023-12-30",
        end_date="2024-01-05",
        parse_dates=False,
    )
    assert len(seen_windows) == 3
    assert df["Tarih"].tolist() == [d.strftime("%d-%m-%Y") for d in dates]
    assert df["TP.DK.USD.A.YTL"].tolist() == [float(i) for i in range(7)]


def test_pagination_basic_false_with_overlap_deduplicates_cleanly(monkeypatch):
    _setup_clean_auth(monkeypatch)
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 3)

    dates = pd.date_range("2024-01-01", periods=7, freq="D")
    records = [{"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": str(i)} for i, d in enumerate(dates)]
    fake_get, _ = _make_paginated_server(records, page_limit=3, overlap=1)
    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2024-01-01",
        end_date="2024-01-07",
        basic=False,
    )
    assert isinstance(df.index, pd.DatetimeIndex)
    assert df.index.name == "Tarih"
    assert len(df) == 7
    assert df.index.is_unique
    assert df.index.is_monotonic_increasing


def test_pagination_propagates_mid_pagination_errors(monkeypatch):
    """HTTP 500 or 403 on page 2 must raise instead of silently returning truncated data."""
    _setup_clean_auth(monkeypatch)
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 3)

    for error_status, expected_exc in ((500, EvdsRequestError), (403, EvdsAuthError)):
        calls = 0

        def fake_get(url, headers=None, proxies=None, _status=error_status):
            nonlocal calls
            calls += 1
            if calls == 1:
                dates = pd.date_range("2024-01-10", periods=3, freq="D")
                items = [{"Tarih": d.strftime("%d-%m-%Y"), "TP_DK_USD_A_YTL": "30.0"} for d in dates]
                return _FakeResponse(200, {"totalCount": 3, "items": items})
            return _FakeResponse(_status, text_body="boom")

        monkeypatch.setattr(requests, "get", fake_get)
        with pytest.raises(expected_exc):
            get_series("TP.DK.USD.A.YTL", start_date="2024-01-01", end_date="2024-01-12")


def test_single_day_range_does_not_loop_even_at_limit_one(monkeypatch):
    _setup_clean_auth(monkeypatch)
    monkeypatch.setattr(gsi, "EVDS_PAGE_LIMIT", 1)

    calls = 0

    def fake_get(url, headers=None, proxies=None):
        nonlocal calls
        calls += 1
        return _FakeResponse(
            200,
            {"totalCount": 1, "items": [{"Tarih": "15-03-2024", "TP_DK_USD_A_YTL": "32.1"}]},
        )

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series("TP.DK.USD.A.YTL", start_date="2024-03-15", end_date="2024-03-15")
    assert calls == 1
    assert len(df) == 1
    assert df["Tarih"].iloc[0] == pd.Timestamp("2024-03-15")


# ---------------------------------------------------------------------------
# 3. Multi-series + mixed missing values + per-series formulas & aggregations
# ---------------------------------------------------------------------------


def test_multi_series_mixed_nulls_empty_strings_and_formula_suffix(monkeypatch):
    _setup_clean_auth(monkeypatch)

    seen_url = None

    def fake_get(url, headers=None, proxies=None):
        nonlocal seen_url
        seen_url = url
        # Simulate different publication lags: one series has None and "" on latest rows,
        # another series is completely null across the window.
        items = [
            {
                "Tarih": "2024-01",
                "TP_DK_USD_A_YTL": "30.15",
                "TP_TUKFIY2025_GENEL-3": "64.86",
                "TP_ALL_NULL": None,
            },
            {
                "Tarih": "2024-02",
                "TP_DK_USD_A_YTL": "",
                "TP_TUKFIY2025_GENEL-3": None,
                "TP_ALL_NULL": "",
            },
            {
                "Tarih": "2024-03",
                "TP_DK_USD_A_YTL": "32.05",
                "TP_TUKFIY2025_GENEL-3": "68.50",
                "TP_ALL_NULL": None,
            },
        ]
        return _FakeResponse(200, {"totalCount": 3, "items": items})

    monkeypatch.setattr(requests, "get", fake_get)

    df = get_series(
        ("TP.DK.USD.A.YTL", "TP.TUKFIY2025.GENEL", "TP.ALL.NULL"),
        start_date=date(2024, 1, 1),
        end_date=date(2024, 3, 31),
        frequency="monthly",
        formulas=("level", "year_to_year_percent_change", "level"),
        aggregation=("avg", "last", "avg"),
    )

    assert "formulas=0-3-0" in seen_url
    assert "aggregationTypes=avg-last-avg" in seen_url
    assert "&frequency=5" in seen_url
    assert list(df.columns) == ["Tarih", "TP.DK.USD.A.YTL", "TP.TUKFIY2025.GENEL-3", "TP.ALL.NULL"]
    assert pd.api.types.is_datetime64_any_dtype(df["Tarih"])
    assert df["TP.DK.USD.A.YTL"].dtype == float
    assert df["TP.TUKFIY2025.GENEL-3"].dtype == float
    assert df["TP.ALL.NULL"].dtype == float
    assert np.isnan(df["TP.DK.USD.A.YTL"].iloc[1])
    assert np.isnan(df["TP.TUKFIY2025.GENEL-3"].iloc[1])
    assert df["TP.ALL.NULL"].isna().all()
    assert df["TP.DK.USD.A.YTL"].iloc[2] == pytest.approx(32.05)


# ---------------------------------------------------------------------------
# 4. Date parsing & env-var lazy date defaults edge cases
# ---------------------------------------------------------------------------


def test_lazy_env_start_and_end_date_with_iso_format(monkeypatch):
    monkeypatch.setenv("START_DATE", "2022-06-15")
    monkeypatch.setenv("END_DATE", "2024-02-29")

    cfg = get_series("TP.DK.USD.A.YTL", debug=True)
    assert isinstance(cfg, RequestConfig)
    assert cfg.start_date == "15-06-2022"
    assert cfg.end_date == "29-02-2024"


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("2024-q1", pd.Timestamp("2024-01-01")),
        ("2024Q4", pd.Timestamp("2024-10-01")),
        ("2024-h1", pd.Timestamp("2024-01-01")),
        ("2024-H2", pd.Timestamp("2024-07-01")),
        ("2024S2", pd.Timestamp("2024-07-01")),
        (2024.0, pd.Timestamp("2024-01-01")),
        (date(2024, 2, 29), pd.Timestamp("2024-02-29")),
        (pd.Timestamp("2024-05-01"), pd.Timestamp("2024-05-01")),
    ],
)
def test_parse_evds_date_variants(raw, expected):
    assert parse_evds_date(raw) == expected


@pytest.mark.parametrize("bad", [None, "", "   ", True, False, 42, 99999999, "not-a-period"])
def test_parse_evds_date_invalid_returns_nat(bad):
    assert pd.isna(parse_evds_date(bad))


def test_parse_evds_dates_fast_path_preserves_name():
    idx = pd.date_range("2024-01-01", periods=3, freq="MS", name="old")
    out = parse_evds_dates(idx, name="Tarih")
    assert isinstance(out, pd.DatetimeIndex)
    assert out.name == "Tarih"
    assert out.tolist() == idx.tolist()


def test_normalize_date_rejects_non_leap_feb_29():
    assert normalize_date("29-02-2024") == "29-02-2024"
    assert normalize_date("2024-02-29") == "29-02-2024"
    with pytest.raises(ValueError):
        normalize_date("29-02-2023")
    with pytest.raises(ValueError):
        normalize_date("2023-02-29")


# ---------------------------------------------------------------------------
# 5. get_metadata & get_series_exp multi-frequency / datagroup edge cases
# ---------------------------------------------------------------------------


def test_get_metadata_mixed_case_and_datagroup_preserves_string_fields(monkeypatch):
    _setup_clean_auth(monkeypatch)
    seen_urls = []

    def fake_get(url, headers=None, proxies=None):
        seen_urls.append(url)
        if "code=bie_abres2" in url:
            return _FakeResponse(
                200,
                [
                    {
                        "SERIE_CODE": "TP.AB.TOPLAM",
                        "DATAGROUP_CODE": "bie_abres2",
                        "FREQUENCY": "3",
                        "FREQUENCY_STR": "HAFTALIK",
                        "START_DATE": "02-01-1987",
                        "END_DATE": "28-11-2026",
                        "UNIT": "Milyon ABD Doları",
                    },
                    {
                        "SERIE_CODE": "TP.AB.C2",
                        "DATAGROUP_CODE": "bie_abres2",
                        "FREQUENCY": "3",
                        "FREQUENCY_STR": "HAFTALIK",
                        "START_DATE": "02-01-1987",
                        "END_DATE": "28-11-2026",
                        "UNIT": "Milyon ABD Doları",
                    },
                ],
            )
        return _FakeResponse(
            200,
            [
                {
                    "SERIE_CODE": "TP.DK.USD.A.YTL",
                    "FREQUENCY": "1",
                    "FREQUENCY_STR": "GÜNLÜK",
                    "START_DATE": "02-01-1950",
                    "END_DATE": "04-12-2026",
                    "UNIT": "TRY",
                }
            ],
        )

    monkeypatch.setattr(requests, "get", fake_get)

    meta_series = get_metadata("tp_dk_usd_a_ytl")
    assert seen_urls[0].endswith("/serieList/type=json&code=TP.DK.USD.A.YTL")
    assert meta_series["FREQUENCY"].iloc[0] == "1"
    assert meta_series["FREQUENCY.STR"].iloc[0] == "GÜNLÜK"

    meta_group = get_metadata("bie_abres2")
    assert seen_urls[1].endswith("/serieList/type=json&code=bie_abres2")
    assert len(meta_group) == 2
    assert list(meta_group["SERIE.CODE"]) == ["TP.AB.TOPLAM", "TP.AB.C2"]
    assert list(meta_group["FREQUENCY"]) == ["3", "3"]


def test_get_metadata_empty_and_auth_errors(monkeypatch):
    _setup_clean_auth(monkeypatch, api_key=None)
    with pytest.raises(EvdsAuthError):
        get_metadata("TP.FG.J0")

    monkeypatch.setenv("EVDS_API_KEY", "VALID_KEY_12345")
    monkeypatch.setattr(requests, "get", lambda url, headers=None, proxies=None: _FakeResponse(200, []))
    with pytest.raises(EvdsEmptyDataError):
        get_metadata("TP.DOES.NOT.EXIST")


def test_get_series_exp_debug_makes_zero_http_calls_and_quarterly_works(monkeypatch):
    _setup_clean_auth(monkeypatch)

    def fail_if_called(*args, **kwargs):
        raise AssertionError("get_series_exp(..., debug=True) must not perform HTTP requests")

    monkeypatch.setattr(requests, "get", fail_if_called)
    dry_res = get_series_exp(
        "TP.GSYIH20.BY.B1GQ",
        start_date="2020-01-01",
        end_date="2024-12-31",
        frequency="quarter",
        aggregation="sum",
        debug=True,
    )
    assert isinstance(dry_res, Result)
    assert isinstance(dry_res.data, RequestConfig)
    assert isinstance(dry_res.metadata, RequestConfig)
    assert dry_res.data.frequency == "quarterly"

    # Now verify live-mocked quarterly get_series_exp with zero pandas warnings
    def fake_get(url, headers=None, proxies=None):
        if "/serieList/" in url:
            return _FakeResponse(
                200,
                [{"SERIE_CODE": "TP.GSYIH20.BY.B1GQ", "FREQUENCY_STR": "ÜÇ AYLIK", "UNIT": "Bin TL"}],
            )
        return _FakeResponse(
            200,
            {
                "totalCount": 2,
                "items": [
                    {"Tarih": "2024-Q1", "TP_GSYIH20_BY_B1GQ": "1000.0"},
                    {"Tarih": "2024-Q2", "TP_GSYIH20_BY_B1GQ": "1200.5"},
                ],
            },
        )

    monkeypatch.setattr(requests, "get", fake_get)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        res = get_series_exp(
            "TP.GSYIH20.BY.B1GQ",
            start_date="2024-01-01",
            end_date="2024-06-30",
            frequency="quarter",
            aggregation="sum",
        )

    pandas_warnings = [
        w for w in caught
        if "Pandas4Warning" in w.category.__name__ or "inplace" in str(w.message).lower()
    ]
    assert pandas_warnings == []
    assert list(res.data.columns) == ["Tarih", "TP.GSYIH20.BY.B1GQ"]
    assert res.data["Tarih"].tolist() == [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-04-01")]
    assert res.metadata["FREQUENCY.STR"].iloc[0] == "ÜÇ AYLIK"
