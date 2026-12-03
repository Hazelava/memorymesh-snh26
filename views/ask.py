import datetime as dt

import pandas as pd
import streamlit as st

import ui

store = ui.get_store()
ui.header("🔎", "Ask & time travel", "What do we believe now, what was true on a past date, and "
          "what did we believe at the time?")
ui.require_memory(store)

ents = ui.entity_options(store)
q1, q2, q3 = st.columns(3)
ent = q1.selectbox("Entity", list(ents), format_func=lambda k: ents[k], key="q_ent")
ent_facts = [f for f in store.all_facts() if f.entity == ent]
att = q2.selectbox("Attribute", sorted({f.attribute for f in ent_facts}), key="q_att")
ctxs = ["global"] + sorted({f.context for f in ent_facts if f.context != "global"})
ctx = q3.selectbox("Context", ctxs, key="q_ctx")

st.subheader("What do we believe right now?")
cur = store.current(ent, att, ctx)
for f in cur:
    st.success(f"**{f.value}**  (context: {f.context}, confidence {f.confidence:.2f}, "
               f"since {f.valid_from}, source: {f.source})")
if not cur:
    st.warning("Nothing currently believed for this attribute in this context.")

st.subheader("Agent context pack")
pack = store.context_pack(ent, ctx)
for w in pack["warnings"]:
    st.warning(w)
if pack["facts"]:
    st.dataframe(pd.DataFrame(pack["facts"])[
        ["attribute", "value", "status", "inherited", "confidence", "source", "source_type", "valid_from"]
    ], hide_index=True, **ui.stretch(st.dataframe))
else:
    st.info("No active facts for this entity and context.")
with st.expander("JSON"):
    st.json(pack)

st.subheader("Time travel")
first = min((f.valid_from for f in store.history(ent, att)), default=None)
st.caption("Pick a date, optionally 'as we knew it on' another date to see what the memory "
           "believed at that time." + (f" Earliest recorded date here: {first}." if first else ""))
w1, w2, w3 = st.columns(3)
va = w1.date_input("What was true on…", dt.date.today(), key="va")
use_ka = w2.checkbox("…as we knew it on", key="use_ka")
ka = w3.date_input("Knowledge date", dt.date.today(), key="ka", disabled=not use_ka)
res = store.as_of(ent, att, va.isoformat(), known_at=ka.isoformat() if use_ka else None,
                  context=ctx)
if res:
    for f in res:
        st.info(f"**{f.value}** (context: {f.context}, source: {f.source})")
else:
    st.warning("Nothing was recorded as true for that date.")

st.subheader("Why do we believe this?")
hist = store.history(ent, att, include_rejected=True)
if hist:
    fid = st.selectbox("Pick a fact", [f.id for f in hist], key="why",
                       format_func=lambda i: next(f"#{f.id} {f.value} [{f.status}]"
                                                  for f in hist if f.id == i))
    ex = store.explain(fid)
    st.write(f"**Source:** {ex['fact'].source} ({ex['fact'].source_type}, trust {ex['fact'].trust})")
    st.write(f"**Reason:** {ex['fact'].reason}")
    for e in ex["events"]:
        st.caption(f"{e['recorded_at']} · {e['action']} · {e['reason']}")
