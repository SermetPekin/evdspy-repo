import datetime as dt

import streamlit as st

from evdspy.EVDSlocal.messages.error_classes import EvdsError
from evdspy.ui import helpers

api_key = helpers.session_api_key()
today = dt.date.today()

st.session_state.setdefault("fetch_params", None)

with st.form("fetch_form"):
    basket_codes = list(st.session_state.basket)
    codes = st.multiselect(
        "Series and datagroups",
        options=basket_codes,
        default=basket_codes,
        accept_new_options=True,
        wrap=len(basket_codes) <= 12,
        key="fetch_codes",
        placeholder="Pick from your basket or type a code, e.g. TP.DK.USD.A.YTL or bie_dkdovytl",
    )
    with st.container(horizontal=True):
        start = st.date_input(
            "Start date",
            value=dt.date(today.year - 3, 1, 1),
            min_value=dt.date(1950, 1, 1),
            max_value=today,
            key="fetch_start",
        )
        end = st.date_input(
            "End date", value=today, min_value=dt.date(1950, 1, 1), key="fetch_end"
        )
    with st.container(horizontal=True):
        frequency = st.selectbox("Frequency", list(helpers.FREQUENCIES), key="fetch_freq")
        aggregation = st.selectbox("Aggregation", list(helpers.AGGREGATIONS), key="fetch_agg")
        formula = st.selectbox("Formula", list(helpers.FORMULAS), key="fetch_formula")
    submitted = st.form_submit_button("Fetch data", icon=":material/download:", type="primary", key="fetch_submit")

if submitted:
    if not codes:
        st.warning("Add at least one code.", icon=":material/playlist_add:")
    elif start > end:
        st.warning("The start date must be before the end date.", icon=":material/event_busy:")
    else:
        clean_codes = tuple(str(c).strip() for c in codes)
        st.session_state.fetch_params = dict(
            codes=clean_codes,
            # Typed codes that aren't in the basket have no known datagroup ("").
            datagroups=tuple(
                st.session_state.basket.get(c, {}).get("datagroup", "") for c in clean_codes
            ),
            start=start,
            end=end,
            frequency=helpers.FREQUENCIES[frequency],
            aggregation=helpers.AGGREGATIONS[aggregation],
            formulas=helpers.FORMULAS[formula],
        )

params = st.session_state.fetch_params
if params is None:
    st.info(
        "Choose codes and options, then select **Fetch data**.",
        icon=":material/show_chart:",
    )
    st.stop()

try:
    tables = helpers.fetch_tables(**params, _api_key=api_key)
except EvdsError as exc:
    st.error(str(exc), title="EVDS request failed")
    st.stop()

basket_items = st.session_state.basket


def table_title(table: dict) -> str:
    if table["key"] == helpers.SERIES_TABLE:
        n = len(table["codes"])
        return f"Selected series ({n})" if n > 1 else table["codes"][0]
    name = basket_items.get(table["key"], {}).get("name")
    return f"{name} ({table['key']})" if name and name != table["key"] else table["key"]


titles = {t["key"]: table_title(t) for t in tables}
if len(tables) > 1:
    keys = list(titles)
    if len(keys) <= 4:
        choice = st.segmented_control(
            "Table", keys, format_func=lambda k: titles[k], default=keys[0], key="fetch_table"
        )
    else:
        choice = st.selectbox("Table", keys, format_func=lambda k: titles[k], key="fetch_table")
    st.caption(
        ":material/info: Each datagroup is its own table, because its dates and frequency can "
        "differ from your other series. The Excel download contains every table."
    )
    table = next((t for t in tables if t["key"] == choice), tables[0])
else:
    table = tables[0]

data, metadata = table["data"], table["metadata"]
for dg, members in table["whole"].items():
    st.caption(
        f":material/bolt: {len(members)} series from `{dg}` were downloaded in a single "
        "request for the whole datagroup, keeping only the ones you picked."
    )
if table["options_dropped"]:
    st.caption(
        ":material/info: EVDS doesn't support aggregation or formulas for whole datagroups, "
        "so this table uses the frequency only. Add its series individually to apply them."
    )

columns = helpers.value_columns(data)
if data.empty or not columns:
    st.warning("EVDS returned no numeric data for this table.", icon=":material/data_alert:")
    st.stop()

label = titles[table["key"]]
chart_columns = columns
if len(columns) > 8:
    chart_columns = st.multiselect(
        "Series to chart",
        columns,
        default=columns[:5],
        key=f"chart_cols_{table['key']}",
        help=f"This table has {len(columns)} series; pick which ones to plot.",
    )
if chart_columns:
    st.echarts_chart(
        helpers.chart_spec(data, chart_columns),
        height=420,
        alt=f"Time series for {label} from {params['start']} to {params['end']}",
    )

with st.container(horizontal=True):
    st.download_button(
        "CSV (this table)",
        data=data.to_csv(index=False).encode("utf-8"),
        file_name=f"evds_{helpers.sheet_name(table)}.csv",
        mime="text/csv",
        icon=":material/csv:",
        on_click="ignore",
    )
    st.download_button(
        "Excel (all tables + metadata)" if len(tables) > 1 else "Excel (data + metadata)",
        data=helpers.to_excel_bytes(tables),
        file_name="evds_data.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        icon=":material/table_view:",
        on_click="ignore",
    )

view = st.segmented_control(
    "View",
    ["Data", "Metadata", "Python code"],
    default="Data",
    key="fetch_view",
    label_visibility="collapsed",
)
if view == "Data":
    st.dataframe(
        data,
        hide_index=True,
        column_config={helpers.DATE_COLUMN: st.column_config.DateColumn("Date", pinned=True)},
        alt=f"Fetched values for {label}",
    )
elif view == "Metadata":
    st.dataframe(metadata, hide_index=True, alt=f"EVDS metadata for {label}")
elif view == "Python code":
    is_group = table["key"] != helpers.SERIES_TABLE
    st.code(
        helpers.build_snippet(
            table["codes"],
            params["start"],
            params["end"],
            params["frequency"],
            None if is_group else params["aggregation"],
            None if is_group else params["formulas"],
            whole=table["whole"],
        ),
        language="python",
    )
