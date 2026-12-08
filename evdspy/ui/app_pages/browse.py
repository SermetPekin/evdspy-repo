import streamlit as st

from evdspy.EVDSlocal.messages.error_classes import EvdsEmptyDataError, EvdsError
from evdspy.ui import basket, helpers

api_key = helpers.session_api_key()

try:
    categories = helpers.load_categories(api_key)
except EvdsError as exc:
    st.error(str(exc), title="Could not load EVDS categories")
    st.stop()

options = helpers.category_options(categories)
labels = dict(options)
category_id = st.selectbox(
    "Category",
    [cat_id for cat_id, _ in options],
    format_func=lambda cat_id: labels[cat_id],
    index=None,
    placeholder="Choose a category",
    key="cat",
    bind="query-params",
)

if category_id is None:
    st.info("Pick a category to list its datagroups.", icon=":material/account_tree:")
    st.stop()

try:
    datagroups = helpers.load_datagroups(category_id, api_key)
except EvdsEmptyDataError:
    st.warning("This category has no datagroups.", icon=":material/folder_off:")
    st.stop()
except EvdsError as exc:
    st.error(str(exc), title="Could not load datagroups")
    st.stop()

st.subheader("Datagroups")
with st.container(horizontal=True, vertical_alignment="center"):
    st.caption(f"{len(datagroups)} datagroups (complete EVDS tables). Select one to see its series.")
    st.download_button(
        "Download list (CSV)",
        data=datagroups.to_csv(index=False).encode("utf-8"),
        file_name=f"evds_datagroups_{category_id}.csv",
        mime="text/csv",
        icon=":material/download:",
        type="tertiary",
        on_click="ignore",
        key="browse_dg_csv",
    )
dg_event = st.dataframe(
    helpers.mark_in_basket(datagroups, basket.get(), code_col="DATAGROUP_CODE"),
    key=f"dg_table_{category_id}",
    on_select="rerun",
    selection_mode="single-row",
    hide_index=True,
    column_config=helpers.table_columns("DATAGROUP_CODE"),
    alt=f"Datagroups in category {labels.get(category_id, category_id)}",
)

if not dg_event.selection.rows:
    st.stop()

dg_row = datagroups.iloc[dg_event.selection.rows[0]]
dg_code = str(dg_row["DATAGROUP_CODE"])
dg_name = helpers.clean_text(dg_row.get("DATAGROUP_NAME_ENG")) or helpers.clean_text(
    dg_row.get("DATAGROUP_NAME")
)
basket.datagroup_card(
    dg_code, dg_name, helpers.clean_text(dg_row.get("FREQUENCY_STR")), key="browse_add_dg"
)

with st.spinner(f"Loading series for {dg_code}...", show_time=True):
    try:
        series = helpers.load_series_list(dg_code, api_key)
    except EvdsError as exc:
        st.error(str(exc), title="Could not load series list")
        st.stop()

    series_view = helpers.mark_in_basket(series, basket.get())

st.subheader("Series")
st.caption(f"{len(series)} series in `{dg_code}`. Tick rows to add single series, or add them all.")
series_event = st.dataframe(
    series_view,
    key=f"series_table_{dg_code}",
    on_select="rerun",
    selection_mode="multi-row",
    hide_index=True,
    column_config=helpers.table_columns("SERIE_CODE"),
    alt=f"Series in datagroup {dg_code}",
)
basket.series_action_bar(series, series_event.selection.rows, key="browse_add")
