"""MemoryMesh: entry point. Run:  streamlit run app.py"""
import streamlit as st

import ui
from memorymesh import config, scenario

st.set_page_config(page_title="MemoryMesh", page_icon="🧠", layout="wide")
ui.inject_css()
store = ui.get_store()

# ---------------------------------------------------------------- sidebar (on every page)
with st.sidebar:
    st.markdown("### 🧠 MemoryMesh")
    st.caption("Conflict-aware long-term memory for AI agents")
    if config.api_key():
        st.markdown(f"🟢 LLM extractor: **Gemini**  \n`{config.model_chain()[0]}`")
    else:
        st.markdown("🟠 No API key: offline rule-based extractor")
    st.divider()
    if st.button("⚡ Load sample data (all 10 at once)", key="load_demo", **ui.stretch(st.button)):
        store.reset()
        ui.clear_views()
        scenario.run(store)
        st.toast("Demo scenario loaded: 10 conflicting inputs processed.", icon="✅")
    st.caption("Instant. For the step-by-step story, open Guided demo.")
    if st.button("🗑 Reset memory", key="reset", **ui.stretch(st.button)):
        store.reset()
        ui.clear_views()
        st.toast("Memory cleared.", icon="🗑")
    st.divider()
    with st.expander("What do the decisions mean?"):
        for k, v in ui.HELP.items():
            st.markdown(f"{ui.ICON[k]} **{k}**: {v}")
    st.caption("🎨 Theme: open the ⋮ menu (top right) → Settings → Light, Dark or system.")

# ---------------------------------------------------------------- pages
home = st.Page("views/home.py", title="Home", icon="🏠", default=True)
others = [st.Page(path, title=title, icon=icon) for path, title, icon, _ in ui.PAGES]
st.session_state["_nav_ready"] = True
try:
    nav = st.navigation([home] + others, position="top")
except TypeError:  # older Streamlit without top navigation
    nav = st.navigation([home] + others)
nav.run()
