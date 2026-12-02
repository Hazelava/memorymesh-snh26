import datetime as dt

import streamlit as st

import ui
from memorymesh import extractor

store = ui.get_store()
ui.header("➕", "Add memory", "Tell the memory something in plain English. The AI extracts the "
          "fact; the rule engine decides what to do with it.")

c1, c2 = st.columns([3, 2])
text = c1.text_area("What happened?", height=130,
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
    except ValueError:
        st.error("Date must look like 2026-03-01.")

last = st.session_state.get("last")
if last:
    st.divider()
    if str(last["extractor"]).startswith("rules"):
        st.warning("Gemini is busy or unreachable right now, so only the basic offline parser ran "
                   "(it understands simple 'X runs/uses/is on Python N' sentences). Wait a few "
                   "seconds and click Remember again for full understanding.")
        st.caption(f"Details: {last['extractor']}")
    else:
        st.caption(f"Extractor used: {last['extractor']}")
    if not last["items"] and not str(last["extractor"]).startswith("rules"):
        st.info("No factual claim found in that text.")
    for title, d in last["items"]:
        ui.show_decision(title, d)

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
            fact, d = store.ingest(e_in, at_in, v_in, context=ctx_in, source=src, source_type=stype,
                                   confidence=conf_in, valid_from=vf_in.isoformat())
            st.session_state["last"] = {"extractor": "manual entry", "items": [
                (f"{fact.display_entity} · {fact.attribute} = {fact.value}", d)]}
            st.rerun()
