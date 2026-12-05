"""Live integration tests against the CBRT EVDS API.

Skipped automatically when EVDS_API_KEY is unavailable (or via `pytest -m "not live"`).
Runs both locally (with your .env) and on GitHub Actions (with secrets.EVDS_API_KEY).
"""

import os
import warnings

import pandas as pd
import pytest

from evdspy import (
    EvdsClient,
    Result,
    get_categories,
    get_datagroups,
    get_metadata,
    get_series,
    get_series_exp,
    search_series,
)
from evdspy.EVDSlocal.config.dotenv import load_env

load_env()
HAS_LIVE_KEY = bool(os.environ.get("EVDS_API_KEY", "").strip())

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(
        not HAS_LIVE_KEY,
        reason="EVDS_API_KEY not configured; skipping live EVDS integration tests",
    ),
]


def test_live_daily_pagination_past_1000_rows():
    df = get_series(
        "TP.DK.USD.A.YTL",
        start_date="2020-01-01",
        end_date="2025-12-31",
        paginate=True,
        cache=False,
    )
    assert isinstance(df, pd.DataFrame)
    assert len(df) > 1000, f"Expected >1000 daily rows after pagination, got {len(df)}"
    assert "Tarih" in df.columns
    assert "index" not in df.columns
    assert pd.api.types.is_datetime64_any_dtype(df["Tarih"])
    assert df["Tarih"].is_monotonic_increasing
    assert df["Tarih"].is_unique
    assert df["Tarih"].iloc[0] <= pd.Timestamp("2020-01-10")


@pytest.mark.parametrize(
    "frequency, aggregation",
    [
        ("month", "mean"),
        ("quarter", "last"),
        ("yearly", "mean"),
    ],
)
def test_live_server_aggregated_frequencies_consistent_tarih_no_warnings(frequency, aggregation):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        df = get_series(
            "TP.DK.USD.A.YTL",
            start_date="2023-01-01",
            end_date="2024-12-31",
            frequency=frequency,
            aggregation=aggregation,
            cache=False,
        )

    pandas_warnings = [
        w for w in caught
        if "Pandas4Warning" in w.category.__name__ or "inplace" in str(w.message).lower()
    ]
    assert pandas_warnings == []
    assert "Tarih" in df.columns
    assert "index" not in df.columns
    assert pd.api.types.is_datetime64_any_dtype(df["Tarih"])
    assert not df.empty


def test_live_get_metadata_and_series_exp():
    meta = get_metadata(("TP.DK.USD.A.YTL", "TP.TUKFIY2025.GENEL"))
    assert len(meta) == 2
    for col in ("SERIE.CODE", "DATAGROUP.CODE", "SERIE.NAME.ENG", "START.DATE", "END.DATE", "FREQUENCY.STR"):
        assert col in meta.columns

    res = get_series_exp("TP.TUKFIY2025.GENEL", start_date="2025-01-01", end_date="2025-12-31")
    assert isinstance(res, Result)
    assert isinstance(res.data, pd.DataFrame) and not res.data.empty
    assert isinstance(res.metadata, pd.DataFrame) and not res.metadata.empty
    assert "Tarih" in res.data.columns


def test_live_client_and_catalog_discovery():
    with EvdsClient(cache=False, timeout=30.0) as client:
        cats = client.get_categories(cache=False)
        assert not cats.empty
        assert "CATEGORY_ID" in cats.columns

        # EVDS3 mode=0 (all datagroups)
        all_dgs = client.get_datagroups(cache=False)
        assert len(all_dgs) > 100
        assert "DATAGROUP_CODE" in all_dgs.columns

        # EVDS3 mode=1 (single datagroup metadata, includes unit BIRIMI_EN)
        single_dg = client.get_datagroups(datagroup="bie_dkdovytl", cache=False)
        assert len(single_dg) == 1
        assert single_dg["DATAGROUP_CODE"].iloc[0] == "bie_dkdovytl"

        # Filter mode=0 by a real CATEGORY_ID from the catalog
        first_cat = all_dgs["CATEGORY_ID"].dropna().iloc[0]
        filtered_dgs = client.get_datagroups(category_id=first_cat, cache=False)
        assert not filtered_dgs.empty

        usd_hits = client.search_series("USD", datagroup="bie_dkdovytl", cache=False)
        assert not usd_hits.empty
        assert any("USD" in str(c) for c in usd_hits["SERIE_CODE"])
