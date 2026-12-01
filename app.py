"""MemoryMesh web app.  Run:  streamlit run app.py"""
import datetime as dt
import os

import altair as alt
import pandas as pd
import streamlit as st

from memorymesh import MemoryStore, config, extractor, scenario, viz

st.set_page_config(page_title="MemoryMesh", page_icon="🧠", layout="wide")

ICON = {"add": "➕", "confirm": "✅", "replace": "🔄", "modify": "✏️", "coexist": "🧩",
        "reject": "⛔", "dispute": "⚠️", "backfill": "⏪", "resolve": "👤"}
HELP = {"add": "New memory", "confirm": "Same fact again, confidence raised",
        "replace": "Newer / stronger fact; old one kept as history",
        "modify": "Refinement of the old fact", "coexist": "Different context, both kept",
        "reject": "Weak source contradicts a strong one; audit log only",
        "dispute": "Comparable evidence on both sides; needs a human",
        "backfill": "Fills a gap in the past timeline", "resolve": "Settled by a human"}


@st.cache_resource
def get_store():
    return MemoryStore(os.environ.get("MEMORYMESH_DB", "memorymesh.db"))


store = get_store()


def show_decision(title, d):
    st.markdown(f"**{ICON.get(d.action, '•')} {d.action.upper()}** &nbsp;·&nbsp; {title}")
    st.caption(d.reason)
    if d.scores.get("new_score") is not None:
        st.caption(f"Trust scores: new claim {d.scores['new_score']} vs existing "
                   f"{d.scores.get('old_score')}")
    if d.flagged_ids:
        st.warning(f"Dependent fact(s) {d.flagged_ids} flagged for review, because they relied on "
                   f"a fact that just changed.")


def facts_table(facts):
    return pd.DataFrame([{
        "id": f.id, "entity": f.display_entity, "attribute": f.attribute, "value": f.value,
        "context": f.context, "status": f.status, "valid from": f.valid_from,
        "valid to": f.valid_to or "now", "confidence": round(f.confidence, 2),
        "source": f.source, "also confirmed by": ", ".join(f.corroborated_by),
        "why": f.reason} for f in facts])


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.title("🧠 MemoryMesh")
    st.caption("Conflict-aware long-term memory for AI agents")
    has_key = bool(config.api_key())
    st.markdown(("🟢 LLM extractor: **Gemini**  \n`" + config.model_chain()[0] + "`") if has_key
                else "🟠 No API key: using the offline rule-based extractor")
    st.divider()
    if st.button("▶ Load demo scenario", use_container_width=True, key="load_demo"):
        store.reset()
        st.session_state["demo_steps"] = scenario.run(store)
        st.success("Demo loaded: 10 conflicting facts processed.")
    if st.button("🗑 Reset memory", use_container_width=True, key="reset"):
        store.reset()
        st.session_state.pop("demo_steps", None)
        st.rerun()
    st.divider()
    with st.expander("What do the decisions mean?"):
        for k, v in HELP.items():
            st.markdown(f"{ICON[k]} **{k}**: {v}")

allf = store.all_facts()
k1, k2, k3, k4, k5 = st.columns(5)
count = lambda s: sum(1 for f in allf if f.status == s)
k1.metric("Believed now", count("current"))
k2.metric("Historical", count("historical"))
k3.metric("Disputed", count("disputed"))
k4.metric("Needs review", count("needs_review"))
k5.metric("Rejected", count("rejected"))

tabs = st.tabs(["➕ Add memory", "🕸 Memory graph", "📅 Timeline", "🔎 Ask & time travel",
                "⚠️ Conflicts & audit", "📊 Benchmark"])
entities = {}
for f in allf:
    entities.setdefault(f.entity, f.display_entity)

# ------------------------------------------------------------------ add memory
with tabs[0]:
    if "demo_steps" in st.session_state:
        with st.expander("Demo scenario: what happened to each of the 10 inputs", expanded=True):
            for title, _, d in st.session_state["demo_steps"]:
                show_decision(title, d)
    c1, c2 = st.columns([3, 2])
    text = c1.text_area("Tell the memory something (plain English)", height=130,
                        placeholder="e.g. We migrated Server A to Python 3.12 last week.")
    src = c2.text_input("Source", "Slack #infra")
    stype = c2.selectbox("Source type (sets how much it is trusted)", extractor.SOURCE_TYPES, index=3)
    vf = c2.text_input("It became true on (optional, YYYY-MM-DD)", "")
    if st.button("Remember", type="primary", key="remember"):
        try:
            if vf:
                dt.date.fromisoformat(vf)
            if not text.strip():
                st.info("Type a sentence first.")
            else:
                out = extractor.ingest_text(store, text, source=src, source_type=stype,
                                            valid_from=vf or None)
                st.session_state["last"] = {
                    "extractor": out["extractor"],
                    "items": [(f"{f.display_entity} · {f.attribute} = {f.value}", d)
                              for f, d in out["results"]]}
                st.rerun()
        except ValueError:
            st.error("Date must look like 2026-03-01.")
    last = st.session_state.get("last")
    if last:
        if str(last["extractor"]).startswith("rules"):
            st.warning("Gemini is busy or unreachable right now, so only the basic offline parser "
                       "ran (it understands simple 'X runs/uses/is on Python N' sentences). "
                       "Wait a few seconds and click Remember again for full understanding.")
            st.caption(f"Details: {last['extractor']}")
        else:
            st.caption(f"Extractor used: {last['extractor']}")
        if not last["items"] and not str(last["extractor"]).startswith("rules"):
            st.info("No factual claim found in that text.")
        for title, d in last["items"]:
            show_decision(title, d)
    with st.expander("Or enter a structured fact by hand (no LLM needed)"):
        with st.form("manual"):
            a, b, c = st.columns(3)
            e_in = a.text_input("Entity", "Server A")
            at_in = b.text_input("Attribute", "python version")
            v_in = c.text_input("Value", "3.13")
            d1, d2, d3 = st.columns(3)
            ctx_in = d1.text_input("Context", "global")
            conf_in = d2.slider("Confidence", 0.1, 1.0, 0.8)
            vf_in = d3.date_input("Valid from", dt.date.today())
            if st.form_submit_button("Add fact"):
                fact, d = store.ingest(e_in, at_in, v_in, context=ctx_in, source=src,
                                       source_type=stype, confidence=conf_in,
                                       valid_from=vf_in.isoformat())
                st.session_state["last"] = {"extractor": "manual entry", "items": [
                    (f"{fact.display_entity} · {fact.attribute} = {fact.value}", d)]}
                st.rerun()

# ------------------------------------------------------------------ graph
with tabs[1]:
    if not allf:
        st.info("Memory is empty. Click **Load demo scenario** in the sidebar.")
    else:
        g1, g2 = st.columns([2, 1])
        pick = g1.selectbox("Entity", ["All"] + [entities[k] for k in entities], key="g_entity")
        show_rej = g2.checkbox("Show rejected claims", value=True, key="g_rej")
        sub = [f for f in allf if (pick == "All" or f.display_entity == pick or
                                   entities[f.entity] == pick) and (show_rej or f.status != "rejected")]
        st.graphviz_chart(viz.graph_dot(sub), use_container_width=True)
        st.caption("🟢 current · ⚪ historical · 🟠 disputed · 🟡 needs review · 🔴 rejected (dashed). "
                   "Green arrows: *superseded by*. Yellow dashed arrows: *depends on*.")

# ------------------------------------------------------------------ timeline
with tabs[2]:
    if not allf:
        st.info("Memory is empty.")
    else:
        t1, t2, t3 = st.columns(3)
        ent = t1.selectbox("Entity", list(entities), format_func=lambda k: entities[k], key="t_ent")
        attrs = sorted({f.attribute for f in allf if f.entity == ent})
        att = t2.selectbox("Attribute", attrs, key="t_att")
        inc = t3.checkbox("Include rejected", value=False, key="t_rej")
        rows = store.history(ent, att, include_rejected=inc)
        if rows:
            today = dt.date.today() + dt.timedelta(days=30)
            df = pd.DataFrame([{
                "claim": f"{f.value} ({f.context})", "start": pd.to_datetime(f.valid_from),
                "end": pd.to_datetime(f.valid_to) if f.valid_to else pd.to_datetime(today),
                "status": f.status} for f in rows])
            colors = alt.Scale(domain=list(viz.STYLE), range=[v[1] for v in viz.STYLE.values()])
            chart = alt.Chart(df).mark_bar(size=22).encode(
                x=alt.X("start:T", title="Valid time"), x2="end:T",
                y=alt.Y("claim:N", sort=None, title=None),
                color=alt.Color("status:N", scale=colors),
                tooltip=["claim", "status", "start", "end"]).properties(height=60 + 38 * len(df))
            st.altair_chart(chart, use_container_width=True)
            st.dataframe(facts_table(rows), use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ ask
with tabs[3]:
    if not allf:
        st.info("Memory is empty.")
    else:
        q1, q2 = st.columns(2)
        ent = q1.selectbox("Entity", list(entities), format_func=lambda k: entities[k], key="q_ent")
        att = q2.selectbox("Attribute", sorted({f.attribute for f in allf if f.entity == ent}), key="q_att")
        st.subheader("What do we believe right now?")
        cur = store.current(ent, att)
        for f in cur:
            st.success(f"**{f.value}**  (context: {f.context}, confidence {f.confidence:.2f}, "
                       f"since {f.valid_from}, source: {f.source})")
        if not cur:
            st.warning("Nothing currently believed for this attribute.")
        st.subheader("Time travel")
        w1, w2, w3 = st.columns([1, 1, 1])
        va = w1.date_input("What was true on…", dt.date(2025, 6, 1), key="va")
        use_ka = w2.checkbox("…as we knew it on", key="use_ka")
        ka = w3.date_input("Knowledge date", dt.date(2026, 2, 15), key="ka", disabled=not use_ka)
        res = store.as_of(ent, att, va.isoformat(), known_at=ka.isoformat() if use_ka else None)
        if res:
            for f in res:
                st.info(f"**{f.value}** (context: {f.context}, source: {f.source})")
        else:
            st.warning("Nothing was recorded as true for that date.")
        st.subheader("Why do we believe this?")
        hist = store.history(ent, att, include_rejected=True)
        if hist:
            fid = st.selectbox("Pick a fact", [f.id for f in hist], key="why",
                               format_func=lambda i: next(f"#{f.id} {f.value} [{f.status}]" for f in hist if f.id == i))
            ex = store.explain(fid)
            st.write(f"**Source:** {ex['fact'].source} ({ex['fact'].source_type}, trust {ex['fact'].trust})")
            st.write(f"**Reason:** {ex['fact'].reason}")
            for e in ex["events"]:
                st.caption(f"{e['recorded_at']} · {e['action']} · {e['reason']}")

# ------------------------------------------------------------------ conflicts
with tabs[4]:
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
                     use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ benchmark
with tabs[5]:
    st.subheader("MemoryMesh vs naive memory")
    st.caption("50 generated conflict cases, 85 questions. Baselines: **Append-all** (remember "
               "everything, return everything) and **Last-write-wins** (return the newest "
               "write). Both get entity resolution for free; they lack time validity, source "
               "trust, context, dependencies and dispute detection.")
    if st.button("Run benchmark", type="primary", key="run_bench"):
        import benchmark
        st.session_state["bench"] = benchmark.run()
    res = st.session_state.get("bench")
    if res:
        names = res["systems"]
        m1, m2, m3 = st.columns(3)
        for col, n in zip((m1, m2, m3), names):
            col.metric(n, f"{res['overall'][n]:.0%}")
        df = pd.DataFrame([{"scenario": k, **{n: c["accuracy"][n] * 100 for n in names}}
                           for k, c in res["categories"].items()]).set_index("scenario")
        st.bar_chart(df, horizontal=True)
        st.dataframe(pd.DataFrame([{"scenario": k, "what it tests": c["label"],
                                    **{n: f"{c['accuracy'][n]:.0%}" for n in names}}
                                   for k, c in res["categories"].items()]),
                     use_container_width=True, hide_index=True)
        st.caption("Accuracy = share of questions answered exactly right. The cases were written "
                   "by the author to exercise the capabilities MemoryMesh is designed for; see "
                   "README for limitations.")
