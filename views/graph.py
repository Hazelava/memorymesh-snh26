import streamlit as st

import ui
from memorymesh import viz

store = ui.get_store()
ui.header("🕸", "Memory graph", "Every fact as a node, coloured by status. Arrows show what "
          "superseded what, and what depends on what.")
ui.require_memory(store)

ents = ui.entity_options(store)
g1, g2 = st.columns([2, 1])
pick = g1.selectbox("Entity", ["All"] + list(ents.values()), key="g_entity")
show_rej = g2.checkbox("Show rejected claims", value=True, key="g_rej")
sub = [f for f in store.all_facts()
       if (pick == "All" or f.display_entity == pick or ents[f.entity] == pick)
       and (show_rej or f.status != "rejected")]
st.graphviz_chart(viz.graph_dot(sub), **ui.stretch(st.graphviz_chart))
st.caption("🟢 current · ⚪ historical · 🟠 disputed · 🟡 needs review · 🔴 rejected (dashed). "
           "Green arrows: *superseded by*. Yellow dashed arrows: *depends on*.")
