import streamlit as st

from evdspy.EVDSlocal.messages.error_classes import EvdsError
from evdspy.ui import basket, helpers

api_key = helpers.session_api_key()

mode = st.segmented_control(
    "Search for",
    ["Series", "Datagroups"],
    default="Series",
    key="find",
    bind="query-params",
    help="Datagroups are complete EVDS tables (codes like `bie_dkdovytl`) that hold many series.",
)
mode = mode or "Series"

# --------------------------------------------------------------------------- datagroups
if mode == "Datagroups":
    st.caption(
        "Find EVDS tables by name, code, or note. Every word must match. "
        "Add them to the basket, or copy their codes for your scripts."
    )
    query = st.text_input(
        "Keywords",
        key="q",
        placeholder="e.g. exchange rate, inflation expectations",
        bind="query-params",
    )

    if not query.strip():
        st.info(
            "Type keywords to find datagroups, or download the full list of EVDS datagroups.",
            icon=":material/table_view:",
        )
        if st.toggle("Prepare the full datagroup catalog for download", key="dg_catalog"):
            try:
                catalog = helpers.load_all_datagroups(api_key)
            except EvdsError as exc:
                st.error(str(exc), title="EVDS request failed")
                st.stop()
            st.download_button(
                f"Download all {len(catalog)} datagroups (CSV)",
                data=catalog.to_csv(index=False).encode("utf-8"),
                file_name="evds_datagroup_catalog.csv",
                mime="text/csv",
                icon=":material/download:",
                type="primary",
                on_click="ignore",
                key="dg_catalog_csv",
            )
        st.stop()

    try:
        groups = helpers.run_datagroup_search(query.strip(), api_key)
    except EvdsError as exc:
        st.error(str(exc), title="EVDS request failed")
        st.stop()

    if groups.empty:
        st.warning(f"No datagroups matched {query!r}.", icon=":material/search_off:")
        st.stop()

    st.caption(f"{len(groups)} datagroups found. Tick rows to add them or copy their codes.")
    event = st.dataframe(
        helpers.mark_in_basket(groups, basket.get(), code_col="DATAGROUP_CODE"),
        key="dg_search_table",
        on_select="rerun",
        selection_mode="multi-row",
        hide_index=True,
        column_config=helpers.table_columns("DATAGROUP_CODE"),
        alt=f"EVDS datagroups matching {query}",
    )
    basket.datagroup_action_bar(groups, event.selection.rows, key="dg_search_add")
    st.stop()

# --------------------------------------------------------------------------- series
st.caption(
    "Search series names, codes, and tags. Every word must match. "
    "Without a datagroup, the 10 best-matching datagroups are searched."
)

with st.container(horizontal=True, vertical_alignment="bottom"):
    query = st.text_input(
        "Keywords",
        key="q",
        placeholder="e.g. consumer price, USD buying",
        bind="query-params",
    )
    datagroup = st.text_input(
        "Datagroup code (optional)",
        key="dg",
        placeholder="e.g. bie_dkdovytl",
        bind="query-params",
        width=260,
    )

if not query.strip():
    st.info("Type one or more keywords to search EVDS series.", icon=":material/search:")
    st.stop()

with st.spinner("Searching EVDS...", show_time=True):
    try:
        results = helpers.run_search(query.strip(), datagroup.strip() or None, api_key)
    except EvdsError as exc:
        st.error(str(exc), title="EVDS request failed")
        st.stop()

if results.empty:
    st.warning(f"No series matched {query!r}.", icon=":material/search_off:")
    st.stop()

st.caption(f"{len(results)} series found. Tick rows to add them, or add them all.")
event = st.dataframe(
    helpers.mark_in_basket(results, basket.get()),
    key="search_table",
    on_select="rerun",
    selection_mode="multi-row",
    hide_index=True,
    column_config=helpers.table_columns("SERIE_CODE"),
    alt=f"EVDS series matching {query}",
)
basket.series_action_bar(results, event.selection.rows, key="search_add")
