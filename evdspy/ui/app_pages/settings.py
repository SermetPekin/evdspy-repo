import streamlit as st

from evdspy.__version__ import __version__
from evdspy.EVDSlocal.common.clear_cache_folder import clear_cache
from evdspy.ui import helpers

# --------------------------------------------------------------------------- API key
with st.container(border=True):
    st.subheader("API key", icon=":material/key:")

    env_key = helpers.configured_api_key()
    session_key = helpers.session_api_key()
    if env_key:
        st.markdown(f":green-badge[:material/check: Configured] `{helpers.obscure_key(env_key)}`")
        st.caption("Read from `EVDS_API_KEY` in your environment or `.env` file.")
    elif session_key:
        st.markdown(f":blue-badge[:material/schedule: This session only] `{helpers.obscure_key(session_key)}`")
        st.caption("Save it to `.env` so you don't need to enter it again.")
    else:
        st.markdown(":orange-badge[:material/warning: Not set]")
        st.caption("[Get a free key from EVDS](https://evds3.tcmb.gov.tr/login), then paste it below.")

    with st.form("key_form", border=False):
        new_key = st.text_input(
            "EVDS API key",
            type="password",
            placeholder="Paste your key",
            key="key_entry",
        )
        with st.container(horizontal=True):
            use_now = st.form_submit_button("Use for this session", key="key_use")
            save = st.form_submit_button(
                "Save to .env", type="primary", icon=":material/save:", key="key_save"
            )

    if use_now or save:
        candidate = (new_key or "").strip()
        if len(candidate) < 10:
            st.error("That doesn't look like an EVDS key (at least 10 characters).")
        else:
            with st.spinner("Checking the key with EVDS..."):
                ok = helpers.key_works(candidate)
            if not ok:
                st.error("EVDS rejected this key. Check it and try again.", title="Invalid key")
            elif save:
                path = helpers.save_key_to_dotenv(candidate)
                st.success(f"Saved to `{path}`. Make sure `.env` is in your `.gitignore`.")
            else:
                st.session_state.session_api_key = candidate
                st.success("Key accepted for this browser session.")

# --------------------------------------------------------------------------- cache
with st.container(border=True):
    st.subheader("Cache", icon=":material/cached:")
    files, size = helpers.cache_stats()
    st.caption(
        f"EVDS responses are cached in `{helpers.cache_folder()}` "
        f"({files} files, {helpers.human_size(size)}). Clear it to force fresh data."
    )

    def _clear() -> None:
        clear_cache()
        st.cache_data.clear()
        st.toast("Cache cleared.", icon=":material/check:")

    st.button("Clear cache", icon=":material/delete_sweep:", on_click=_clear, key="clear_cache")

# --------------------------------------------------------------------------- about
with st.container(border=True):
    st.subheader("About", icon=":material/info:")
    st.table(
        {
            "Version": f"evdspy {__version__}",
            "Documentation": "[evdspy-repo.readthedocs.io](https://evdspy-repo.readthedocs.io/en/latest/)",
            "Source": "[github.com/SermetPekin/evdspy-repo](https://github.com/SermetPekin/evdspy-repo)",
            "EVDS": "[evds3.tcmb.gov.tr](https://evds3.tcmb.gov.tr)",
        },
        border="horizontal",
        width="content",
        alt="evdspy version and project links",
    )
