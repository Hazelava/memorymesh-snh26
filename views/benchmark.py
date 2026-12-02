import altair as alt
import pandas as pd
import streamlit as st

import ui

ui.header("📊", "Benchmark", "MemoryMesh vs two naive memories on 50 generated conflict cases "
          "(85 questions).")
st.caption("**Append-all** remembers everything and returns everything. **Last-write-wins** returns "
           "the newest write. Both get entity resolution for free; they lack time validity, source "
           "trust, context, dependencies and dispute detection.")

if st.button("Run benchmark", type="primary", key="run_bench"):
    import benchmark
    st.session_state["bench"] = benchmark.run()

res = st.session_state.get("bench")
if res:
    names = res["systems"]
    for col, n in zip(st.columns(len(names)), names):
        with col.container(border=True):
            st.metric(n, f"{res['overall'][n]:.0%}")
    long = pd.DataFrame([{"scenario": k, "system": n, "accuracy": c["accuracy"][n] * 100}
                         for k, c in res["categories"].items() for n in names])
    chart = alt.Chart(long).mark_bar().encode(
        y=alt.Y("scenario:N", title=None, sort=None),
        yOffset="system:N",
        x=alt.X("accuracy:Q", title="Accuracy (%)", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("system:N", title=None),
        tooltip=["scenario", "system", alt.Tooltip("accuracy:Q", format=".0f")]
    ).properties(height=34 * len(res["categories"]) + 40)
    st.altair_chart(chart, **ui.stretch(st.altair_chart))
    st.dataframe(pd.DataFrame([{"scenario": k, "what it tests": c["label"],
                                **{n: f"{c['accuracy'][n]:.0%}" for n in names}}
                               for k, c in res["categories"].items()]),
                 hide_index=True, **ui.stretch(st.dataframe))
    st.caption("Accuracy = share of questions answered exactly right. The cases were written by the "
               "author to exercise the capabilities MemoryMesh is designed for; see the README for "
               "limitations.")
else:
    st.info("Press **Run benchmark** to compare the three memories live.")
