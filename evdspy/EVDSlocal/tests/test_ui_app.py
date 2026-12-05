"""Tests for the Streamlit explorer (``evdspy ui``). All EVDS calls are mocked."""
import datetime as dt
import io
from unittest.mock import patch

import pandas as pd
import pytest

# The web app needs Streamlit, which is only installed on Python 3.11+.
pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from evdspy.ui import APP_PATH, helpers  # noqa: E402

DATA = pd.DataFrame(
    {
        "Tarih": pd.to_datetime(["2024-01-01", "2024-02-01", "2024-03-01"]),
        "TP.DK.USD.A.YTL": [30.0, 31.0, 32.5],
        "TP.DK.EUR.A.YTL": [33.0, 34.0, 35.0],
    }
)
META = pd.DataFrame({"SERIE.CODE": ["TP.DK.USD.A.YTL"], "SERIE.NAME.ENG": ["US Dollar (Buying)"]})
SERIES = pd.DataFrame(
    {
        "SERIE_CODE": ["TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"],
        "SERIE_NAME_ENG": ["US Dollar (Buying)", "Euro (Buying)"],
        "DATAGROUP_CODE": ["bie_dkdovytl", "bie_dkdovytl"],
        "EXTRA": [1, 2],
    }
)


# --------------------------------------------------------------------------- pure helpers
def test_add_to_basket_dedupes_keeps_order_and_counts_new():
    basket, added = helpers.add_to_basket({"A": "a"}, {"B": "b", "A": "x", " C ": "c", "": "e"})
    assert basket == {"A": "a", "B": "b", "C": "c"}
    assert added == 2


def test_basket_items_use_clean_english_names_with_fallback():
    df = pd.DataFrame(
        {
            "SERIE_CODE": ["TP.A", "TP.B"],
            "SERIE_NAME_ENG": ["(USD)  US  Dollar", None],
            "SERIE_NAME": ["x", "Türkçe  ad"],
        }
    )
    df["DATAGROUP_CODE"] = ["bie_a", "bie_b"]
    assert helpers.basket_items(df) == {
        "TP.A": {"name": "(USD) US Dollar", "datagroup": "bie_a"},
        "TP.B": {"name": "Türkçe ad", "datagroup": "bie_b"},
    }


def test_remove_at():
    basket = {"A": "a", "B": "b", "C": "c"}
    assert list(helpers.remove_at(basket, 1)) == ["A", "C"]
    assert helpers.remove_at(basket, 5) == basket


def test_basket_frame_and_mark_in_basket():
    frame = helpers.basket_frame(
        {"TP.A": {"name": "Dollar", "datagroup": "bie_a"}, "bie_x": {"name": "", "datagroup": ""}}
    )
    assert list(frame.columns) == ["Item", "Code", "Type", "Remove"]
    assert frame["Item"].tolist() == ["Dollar", "bie_x"]
    assert frame["Type"].tolist() == [["Series"], ["Datagroup"]]
    flagged = helpers.mark_in_basket(SERIES, {"TP.DK.EUR.A.YTL": "Euro"})
    assert flagged.columns[0] == "In basket"
    assert flagged["In basket"].tolist() == [False, True]


def test_pick_columns_keeps_known_columns_in_order():
    out = helpers.pick_columns(SERIES, helpers.SERIES_COLUMNS)
    assert list(out.columns) == ["SERIE_CODE", "SERIE_NAME_ENG", "DATAGROUP_CODE"]


def test_category_options_indents_by_level_and_normalizes_ids():
    cats = pd.DataFrame(
        {
            "CATEGORY_ID": [25.0, 2502.0],
            "TOPIC_TITLE_ENG": ["EXCHANGE RATES", "  GOLD   STATISTICS "],
            "SEVIYE": [1, 2],
        }
    )
    assert helpers.category_options(cats) == [
        ("25", "EXCHANGE RATES (25)"),
        ("2502", "· GOLD STATISTICS (2502)"),
    ]


def test_build_snippet_single_and_multi():
    start, end = dt.date(2024, 1, 1), dt.date(2024, 12, 31)
    single = helpers.build_snippet(["TP.A"], start, end)
    assert "get_series_exp(\n    'TP.A',\n    start_date='01-01-2024',\n    end_date='31-12-2024',\n)" in single
    assert "frequency" not in single

    multi = helpers.build_snippet(["TP.A", "TP.B"], start, end, "monthly", "avg", "yoy")
    assert "'TP.A',\n        'TP.B'," in multi
    assert "frequency='monthly'" in multi and "aggregation='avg'" in multi and "formulas='yoy'" in multi
    compile(multi, "<snippet>", "exec")


def test_chart_spec_uses_numeric_columns_only():
    df = DATA.assign(LABEL=["a", "b", "c"])
    spec = helpers.chart_spec(df)
    assert [s["name"] for s in spec["series"]] == ["TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"]
    assert list(spec["dataset"]["source"].columns) == ["Tarih", "TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"]


def test_to_excel_bytes_writes_both_sheets():
    tables = [
        dict(key=helpers.SERIES_TABLE, data=DATA, metadata=META),
        dict(key="bie_dkdovytl", data=DATA, metadata=META),
    ]
    raw = helpers.to_excel_bytes(tables)
    sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None)
    assert set(sheets) == {"series", "bie_dkdovytl", "metadata"}
    assert len(sheets["series"]) == 3
    assert sheets["metadata"]["TABLE"].tolist() == ["series", "bie_dkdovytl"]


@pytest.mark.parametrize("formula", [v for v in helpers.FORMULAS.values() if v])
def test_formula_options_are_accepted_by_library(formula):
    from evdspy.EVDSlocal.index_requests.get_series_indexes_utils import FORMULA_ALIASES

    assert formula.replace("_", "").lower() in FORMULA_ALIASES


# --------------------------------------------------------------------------- app
def _app() -> AppTest:
    return AppTest.from_file(str(APP_PATH), default_timeout=30)


def test_app_points_to_settings_when_no_key():
    with patch("evdspy.ui.helpers.configured_api_key", return_value=None):
        at = _app().run()
    assert not at.exception
    assert any("API key is required" in (i.proto.title or "") for i in at.info)
    assert at.page_link


def test_settings_page_saves_session_key():
    with patch("evdspy.ui.helpers.configured_api_key", return_value=None), patch(
        "evdspy.ui.helpers.key_works", return_value=True
    ):
        at = _app().run()
        at.switch_page("app_pages/settings.py").run()
        at.text_input(key="key_entry").set_value("ABCDEFGHIJ")
        at.button(key="key_use").click().run()
        assert not at.exception
        assert at.session_state["session_api_key"] == "ABCDEFGHIJ"
        assert at.success

        # The key now unlocks the other pages.
        at.switch_page("app_pages/search.py").run()
    assert not at.exception
    assert at.text_input(key="q")


def test_settings_page_rejects_short_key():
    with patch("evdspy.ui.helpers.configured_api_key", return_value=None):
        at = _app().run()
        at.switch_page("app_pages/settings.py").run()
        at.text_input(key="key_entry").set_value("short")
        at.button(key="key_use").click().run()
    assert not at.exception
    assert at.error
    assert at.session_state["session_api_key"] is None


def test_obscure_key_and_human_size():
    assert helpers.obscure_key("ABCDEFGHIJ") == "AB••••••IJ"
    assert helpers.human_size(512) == "512 B"
    assert helpers.human_size(2048) == "2.0 KB"


def test_search_add_all_fills_basket_and_sidebar():
    with patch("evdspy.ui.helpers.configured_api_key", return_value="KEY"), patch(
        "evdspy.ui.helpers.search_series", return_value=SERIES
    ):
        at = _app()
        at.session_state["basket"] = {
            "TP.DK.USD.A.YTL": {"name": "US Dollar (Buying)", "datagroup": "bie_dkdovytl"}
        }
        at.run()
        at.text_input(key="q").set_value("dollar").run()
        assert not at.exception
        table = at.main.dataframe[0].value
        assert table["In basket"].tolist() == [True, False]
        assert at.button(key="search_add_selected").disabled

        at.button(key="search_add_all").click().run()
    assert not at.exception
    assert at.session_state["basket"] == {
        "TP.DK.USD.A.YTL": {"name": "US Dollar (Buying)", "datagroup": "bie_dkdovytl"},
        "TP.DK.EUR.A.YTL": {"name": "Euro (Buying)", "datagroup": "bie_dkdovytl"},
    }
    # Everything is in the basket now, so "Add all" is disabled.
    assert at.button(key="search_add_all").disabled
    sidebar_table = at.sidebar.dataframe[0].value
    assert sidebar_table["Code"].tolist() == ["TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"]
    assert at.sidebar.button(key="basket_fetch").label == "Fetch 2 series"


def test_sidebar_clear_empties_basket():
    with patch("evdspy.ui.helpers.configured_api_key", return_value="KEY"):
        at = _app()
        at.session_state["basket"] = {
            "TP.A": {"name": "A", "datagroup": ""},
            "TP.B": {"name": "B", "datagroup": ""},
        }
        at.run()
        at.sidebar.button(key="basket_clear").click().run()
    assert not at.exception
    assert at.session_state["basket"] == {}


def test_fetch_page_renders_chart_and_snippet():
    with patch("evdspy.ui.helpers.configured_api_key", return_value="KEY"), patch(
        "evdspy.ui.helpers.get_series_exp"
    ) as fake:
        fake.return_value.data = DATA
        fake.return_value.metadata = META
        at = _app().run()
        at.switch_page("app_pages/fetch.py").run()
        at.multiselect(key="fetch_codes").set_value(["TP.DK.USD.A.YTL", "TP.DK.EUR.A.YTL"])
        at.selectbox(key="fetch_freq").select("Monthly")
        at.button(key="fetch_submit").click().run()
        assert not at.exception
        assert fake.call_args.kwargs["frequency"] == "monthly"
        assert len(at.echarts_chart[0].spec["series"]) == 2

        at.segmented_control(key="fetch_view").set_value("Python code").run()
    assert not at.exception
    assert "frequency='monthly'" in at.code[0].value


# --------------------------------------------------------------------------- datagroup shortcut
MANY = [f"TP.X.{i}" for i in range(12)]


def test_plan_fetch_uses_datagroup_above_threshold_only():
    codes = [*MANY, "TP.SOLO", "TP.Y.1", "bie_z"]
    groups = ["bie_x"] * 12 + ["bie_solo", "bie_y", ""]
    whole, singles = helpers.plan_fetch(codes, groups)
    assert whole == {"bie_x": MANY}
    assert singles == ["TP.SOLO", "TP.Y.1", "bie_z"]

    # Exactly the threshold (10) is not enough.
    whole, singles = helpers.plan_fetch(MANY[:10], ["bie_x"] * 10)
    assert whole == {} and singles == MANY[:10]


@pytest.mark.parametrize("extra", [{"aggregation": "avg"}, {"formulas": "yoy"}])
def test_plan_fetch_disabled_when_evds_would_reject_datagroup(extra):
    whole, singles = helpers.plan_fetch(MANY, ["bie_x"] * 12, **extra)
    assert whole == {} and singles == MANY


def _fake_exp(index, **kwargs):
    """Fake get_series_exp: a datagroup returns every member plus extras."""
    from types import SimpleNamespace

    dates = pd.to_datetime(["2024-01-01", "2024-02-01"])
    if index == "bie_x":
        cols = [*MANY, "TP.X.UNWANTED"]
    else:
        cols = list(index) if isinstance(index, list) else [index]
    data = pd.DataFrame({"Tarih": dates, **{c: [1.0, 2.0] for c in cols}})
    meta = pd.DataFrame({"SERIE.CODE": cols})
    return SimpleNamespace(data=data, metadata=meta)


def test_fetch_series_downloads_datagroup_once_and_drops_unwanted():
    with patch("evdspy.ui.helpers.get_series_exp", side_effect=_fake_exp) as fake:
        data, meta, whole = helpers.fetch_series(
            (*MANY, "TP.SOLO"),
            ("bie_x",) * 12 + ("bie_solo",),
            dt.date(2024, 1, 1),
            dt.date(2024, 2, 29),
            None,
            None,
            None,
            "KEY",
        )
    requested = [c.args[0] for c in fake.call_args_list]
    assert requested == ["bie_x", ["TP.SOLO"]]
    assert list(data.columns) == ["Tarih", *MANY, "TP.SOLO"]
    assert "TP.X.UNWANTED" not in meta["SERIE.CODE"].tolist()
    assert len(meta) == 13
    assert whole == {"bie_x": MANY}


def test_snippet_for_datagroup_plan_runs_and_selects_columns():
    code = helpers.build_snippet(
        [*MANY, "TP.SOLO"],
        dt.date(2024, 1, 1),
        dt.date(2024, 2, 29),
        frequency="monthly",
        whole={"bie_x": MANY},
    )
    assert "get_series_exp('bie_x', **options)" in code
    namespace: dict = {}
    with patch("evdspy.get_series_exp", side_effect=_fake_exp):
        exec(code, namespace)
    assert list(namespace["df"].columns) == ["Tarih", *MANY, "TP.SOLO"]


# --------------------------------------------------------------------------- datagroups in the basket
def test_frequency_labels_are_translated():
    df = pd.DataFrame({"DATAGROUP_CODE": ["bie_a", "bie_b"], "FREQUENCY_STR": ["ÜÇ AYLIK", "Unknown"]})
    out = helpers.pick_columns(df, helpers.DATAGROUP_COLUMNS)
    assert out["FREQUENCY_STR"].tolist() == ["Quarterly", "Unknown"]


def test_basket_summary_and_datagroup_snippet():
    basket = {"TP.A": {}, "TP.B": {}, "bie_x": {}}
    assert helpers.basket_summary(basket) == "2 series · 1 datagroup"
    assert helpers.basket_summary({}) == "nothing"
    snippet = helpers.datagroup_list_snippet({"bie_x": {"name": "Exchange rates", "datagroup": ""}})
    assert "'bie_x',  # Exchange rates" in snippet
    compile(snippet, "<snippet>", "exec")


def test_fetch_tables_keeps_datagroups_separate_and_drops_unsupported_options():
    helpers.fetch_tables.clear()
    with patch("evdspy.ui.helpers.get_series_exp", side_effect=_fake_exp) as fake:
        tables = helpers.fetch_tables(
            ("TP.SOLO", "bie_x"),
            ("bie_solo", ""),
            dt.date(2024, 1, 1),
            dt.date(2024, 2, 29),
            "monthly",
            "avg",
            None,
            "KEY",
        )
    assert [t["key"] for t in tables] == [helpers.SERIES_TABLE, "bie_x"]
    assert list(tables[0]["data"].columns) == ["Tarih", "TP.SOLO"]
    assert "TP.X.UNWANTED" in tables[1]["data"].columns  # the whole datagroup table
    assert tables[1]["options_dropped"] and not tables[0]["options_dropped"]
    group_call = next(c for c in fake.call_args_list if c.args[0] == "bie_x")
    assert "aggregation" not in group_call.kwargs and group_call.kwargs["frequency"] == "monthly"


def test_datagroup_search_adds_datagroups_and_shows_codes():
    groups = pd.DataFrame(
        {
            "DATAGROUP_CODE": ["bie_dkdovytl", "bie_dkefkytl"],
            "DATAGROUP_NAME_ENG": ["Indicative Exchange Rates", "Effective Exchange Rates"],
            "FREQUENCY_STR": ["GÜNLÜK", "GÜNLÜK"],
        }
    )
    with patch("evdspy.ui.helpers.configured_api_key", return_value="KEY"), patch(
        "evdspy.ui.helpers.search_datagroups", return_value=groups
    ):
        at = _app()
        at.query_params["find"] = "Datagroups"
        at.run()
        at.text_input(key="q").set_value("exchange").run()
        assert not at.exception
        table = at.main.dataframe[0].value
        assert table["FREQUENCY_STR"].tolist() == ["Daily", "Daily"]
        assert at.button(key="dg_search_add_selected").disabled
    assert not at.code  # no snippet until something is selected


def test_fetch_page_shows_datagroup_as_its_own_table():
    def fake(index, **kwargs):
        return _fake_exp(index, **kwargs)

    with patch("evdspy.ui.helpers.configured_api_key", return_value="KEY"), patch(
        "evdspy.ui.helpers.get_series_exp", side_effect=fake
    ):
        at = _app()
        at.session_state["basket"] = {
            "TP.SOLO": {"name": "Solo", "datagroup": "bie_solo"},
            "bie_x": {"name": "Table X", "datagroup": ""},
        }
        at.run()
        at.switch_page("app_pages/fetch.py").run()
        at.button(key="fetch_submit").click().run()
        assert not at.exception
        assert list(at.segmented_control(key="fetch_table").options) == ["TP.SOLO", "Table X (bie_x)"]
        # Switch to the datagroup table: 13 numeric columns, so the chart picker appears.
        at.segmented_control(key="fetch_table").set_value("bie_x").run()
    assert not at.exception
    assert at.multiselect(key="chart_cols_bie_x")
    assert len(at.echarts_chart[0].spec["series"]) == 5
