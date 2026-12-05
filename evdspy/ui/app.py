"""evdspy Streamlit app entrypoint.

Run with ``evdspy ui`` (or ``streamlit run evdspy/ui/app.py``).
"""
import streamlit as st

from evdspy.ui import basket, helpers

# A wider sidebar keeps every basket column (name, code, type, remove) visible.
st.set_page_config(page_icon=":material/insights:", layout="wide", initial_sidebar_state=440)

basket.init()
st.session_state.setdefault("session_api_key", None)

settings_page = st.Page(
    "app_pages/settings.py",
    title="Settings",
    icon=":material/settings:",
    help="API key, cache, and version information.",
)
page = st.navigation(
    [
        st.Page(
            "app_pages/search.py",
            title="Search",
            icon=":material/search:",
            help="Find EVDS series codes by keyword, optionally inside one datagroup.",
        ),
        st.Page(
            "app_pages/browse.py",
            title="Browse",
            icon=":material/account_tree:",
            help="Drill down from category to datagroup to the series it contains.",
        ),
        st.Page(
            "app_pages/fetch.py",
            title="Fetch",
            icon=":material/show_chart:",
            help=(
                "Download data for the codes in your basket, preview a chart, "
                "export CSV or Excel, and copy the matching Python code."
            ),
        ),
        settings_page,
    ],
    position="top",
)


with st.sidebar:
    basket.render_sidebar()

st.title(page.title, icon=page.icon)

has_key = bool(helpers.configured_api_key() or helpers.session_api_key())
if not has_key and page.title != settings_page.title:
    st.info(
        "Add your free EVDS API key on the Settings page to start exploring.",
        title="An EVDS API key is required",
        icon=":material/key:",
    )
    st.page_link(settings_page, label="Open settings", icon=":material/settings:")
    st.stop()

page.run()
