"""The basket: sidebar panel and the "add" actions used by pages.

The basket holds series codes and whole datagroup codes (``bie_...``) as
``{code: {"name": ..., "datagroup": ...}}`` in insertion order.
"""
from __future__ import annotations

from typing import Sequence

import pandas as pd
import streamlit as st

from evdspy.ui import helpers

FETCH_PAGE = "app_pages/fetch.py"
Item = dict[str, str]


# --------------------------------------------------------------------------- state
def init() -> None:
    st.session_state.setdefault("basket", {})


def get() -> dict[str, Item]:
    return st.session_state.basket


def _set(basket: dict[str, Item]) -> None:
    st.session_state.basket = basket
    # The Fetch form's code picker defaults to the basket; drop its stale value.
    st.session_state.pop("fetch_codes", None)


def add(items: dict[str, Item]) -> None:
    basket, added = helpers.add_to_basket(get(), items)
    _set(basket)
    skipped = len(items) - added
    if added:
        note = f" · {skipped} already in basket" if skipped else ""
        st.toast(f"Added {added} to the basket{note}.", icon=":material/add_shopping_cart:")
    else:
        st.toast("Already in the basket.", icon=":material/info:")


def _remove_clicked() -> None:
    click = st.session_state.get("basket_remove")
    if click is None:
        return
    _set(helpers.remove_at(get(), click.row))


def _clear() -> None:
    _set({})


# --------------------------------------------------------------------------- sidebar
def render_sidebar() -> None:
    basket = get()
    st.subheader(f"Basket :gray-badge[{len(basket)}]", icon=":material/shopping_basket:")

    if not basket:
        st.caption(
            "Empty for now. On **Search** or **Browse**, add single series or whole "
            "datagroups (complete EVDS tables) here."
        )
        return

    frame = helpers.basket_frame(basket)
    st.dataframe(
        frame,
        key="basket_table",
        hide_index=True,
        column_config={
            "Item": st.column_config.TextColumn("Item", width=140),
            "Code": st.column_config.TextColumn("Code", width=112),
            "Type": st.column_config.MultiselectColumn(
                "Type",
                options=["Series", "Datagroup"],
                color=["#2563EB", "#7C3AED"],
                width=86,
            ),
            "Remove": st.column_config.ButtonColumn(
                "",
                width=36,
                type="tertiary",
                key="basket_remove",
                on_click=_remove_clicked,
                help="Remove from basket",
            ),
        },
        alt="Series and datagroups in your basket",
    )
    if st.button(
        f"Fetch {helpers.basket_summary(basket)}",
        icon=":material/show_chart:",
        type="primary",
        width="stretch",
        key="basket_fetch",
    ):
        st.switch_page(FETCH_PAGE)
    st.button(
        "Clear basket",
        icon=":material/delete_sweep:",
        type="tertiary",
        on_click=_clear,
        key="basket_clear",
    )


# --------------------------------------------------------------------------- page actions
def _add_table(table: pd.DataFrame) -> None:
    add(helpers.basket_items(table))


def series_action_bar(table: pd.DataFrame, selected_rows: Sequence[int], key: str) -> None:
    """Buttons to add the selected series or every series in ``table``."""
    selected = helpers.basket_items(table.iloc[list(selected_rows)]) if selected_rows else {}
    total = len(table)
    in_basket = get()
    new_count = sum(helpers.clean_text(code) not in in_basket for code in table["SERIE_CODE"])

    with st.container(horizontal=True, vertical_alignment="center"):
        st.button(
            f"Add {len(selected)} selected" if selected else "Add selected",
            icon=":material/add:",
            type="primary",
            disabled=not selected,
            key=f"{key}_selected",
            on_click=add,
            args=(selected,),
        )
        st.button(
            f"Add all {total} series",
            icon=":material/playlist_add:",
            disabled=new_count == 0,
            key=f"{key}_all",
            on_click=_add_table,
            args=(table,),
            help=None if new_count else "Every series here is already in the basket.",
        )


def datagroup_action_bar(table: pd.DataFrame, selected_rows: Sequence[int], key: str) -> None:
    """Add selected datagroups, download the list, and show their codes for copying."""
    selected = helpers.datagroup_items(table.iloc[list(selected_rows)]) if selected_rows else {}

    with st.container(horizontal=True, vertical_alignment="center"):
        st.button(
            f"Add {len(selected)} datagroup{'s' if len(selected) != 1 else ''}"
            if selected
            else "Add selected datagroups",
            icon=":material/add:",
            type="primary",
            disabled=not selected,
            key=f"{key}_selected",
            on_click=add,
            args=(selected,),
        )
        st.download_button(
            "Download list (CSV)",
            data=table.to_csv(index=False).encode("utf-8"),
            file_name="evds_datagroups.csv",
            mime="text/csv",
            icon=":material/download:",
            on_click="ignore",
            key=f"{key}_csv",
        )

    if selected:
        st.caption("Codes for your scripts (copy with the button at the top right):")
        st.code(helpers.datagroup_list_snippet(selected), language="python")


def datagroup_card(code: str, name: str, frequency: str, key: str) -> None:
    """Compact summary of one datagroup with a button to add the whole table."""
    with st.container(border=True, horizontal=True, vertical_alignment="center"):
        with st.container(gap="small"):
            st.markdown(f"**{name or code}**")
            st.caption(f"Datagroup `{code}`" + (f" · {frequency}" if frequency else ""))
        st.button(
            "In basket" if code in get() else "Add whole datagroup",
            icon=":material/check:" if code in get() else ":material/table_view:",
            disabled=code in get(),
            key=key,
            on_click=add,
            args=({code: {"name": name or code, "datagroup": ""}},),
            help="Fetches the complete EVDS table in one request; it appears as its own table on Fetch.",
        )
