import pandas as pd
import streamlit as st

import ui

store = ui.get_store()
ui.header("⚠️", "Conflicts & audit", "Settle what the memory could not decide, and read every "
          "decision it has ever made.")

conf = store.conflicts()
st.subheader("Needs a human decision")
if not conf:
    st.success("No open conflicts.")
for f in conf:
    with st.container(border=True):
        st.markdown(f"**#{f.id} {f.display_entity} · {f.attribute} = {f.value}**  `{f.status}`")
        st.caption(f.reason)
        b1, b2, _ = st.columns([1, 1, 4])
        if b1.button("Keep", key=f"keep{f.id}"):
            store.resolve(f.id, keep=True)
            st.rerun()
        if b2.button("Reject", key=f"rej{f.id}"):
            store.resolve(f.id, keep=False)
            st.rerun()

st.subheader("Audit log (every decision, newest first)")
ev = store.events()
if ev:
    st.dataframe(pd.DataFrame(ev[::-1])[["id", "recorded_at", "action", "entity", "attribute",
                                         "value", "source", "reason"]],
                 hide_index=True, **ui.stretch(st.dataframe))
else:
    st.caption("Nothing yet.")
