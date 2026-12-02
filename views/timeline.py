import datetime as dt

import altair as alt
import pandas as pd
import streamlit as st

import ui
from memorymesh import viz

store = ui.get_store()
ui.header("📅", "Timeline", "When each value was true. Old values stay visible as history.")
ui.require_memory(store)

ents = ui.entity_options(store)
t1, t2, t3 = st.columns(3)
ent = t1.selectbox("Entity", list(ents), format_func=lambda k: ents[k], key="t_ent")
attrs = sorted({f.attribute for f in store.all_facts() if f.entity == ent})
att = t2.selectbox("Attribute", attrs, key="t_att")
inc = t3.checkbox("Include rejected", value=False, key="t_rej")
rows = store.history(ent, att, include_rejected=inc)
if rows:
    far = dt.date.today() + dt.timedelta(days=30)
    df = pd.DataFrame([{
        "claim": f"{f.value} ({f.context})", "start": pd.to_datetime(f.valid_from),
        "end": pd.to_datetime(f.valid_to) if f.valid_to else pd.to_datetime(far),
        "status": f.status} for f in rows])
    colors = alt.Scale(domain=list(viz.STYLE), range=[v[1] for v in viz.STYLE.values()])
    chart = alt.Chart(df).mark_bar(size=22).encode(
        x=alt.X("start:T", title="Valid time"), x2="end:T",
        y=alt.Y("claim:N", sort=None, title=None),
        color=alt.Color("status:N", scale=colors),
        tooltip=["claim", "status", "start", "end"]).properties(height=60 + 38 * len(df))
    st.altair_chart(chart, **ui.stretch(st.altair_chart))
    st.dataframe(ui.facts_table(rows), hide_index=True, **ui.stretch(st.dataframe))
