import streamlit as st

import ui

store = ui.get_store()
c = ui.counts(store)

st.markdown("""
<div class="mm-hero">
  <h1>🧠 MemoryMesh</h1>
  <p><b>AI memory that knows what is true now, what used to be true, and who said so.</b></p>
  <p>Most agent memory just stores and retrieves. MemoryMesh decides whether new information should
  <i>replace, refine, coexist with, confirm or be rejected</i> against what it already knows, and
  explains every decision.</p>
  <span class="mm-pill">⏱ Time-aware</span><span class="mm-pill">🔗 Source-tracked</span>
  <span class="mm-pill">🧾 Explainable</span><span class="mm-pill">👤 Human-in-the-loop</span>
</div>
""", unsafe_allow_html=True)

st.subheader("Memory at a glance")
cols = st.columns(5)
cards = [("Believed now", "current", "Facts currently held to be true"),
         ("Historical", "historical", "Were true once; kept as history, never deleted"),
         ("Disputed", "disputed", "Comparable evidence on both sides; a human decides"),
         ("Needs review", "needs_review", "Relied on a fact that has since changed"),
         ("Rejected", "rejected", "Too weak to accept; kept in the audit log")]
for col, (label, key, tip) in zip(cols, cards):
    with col.container(border=True):
        st.metric(label, c[key], help=tip)

if sum(c.values()) == 0:
    st.info("👋 Memory is empty. Open the **Guided demo** to watch it work, or press "
            "**Load demo scenario** in the sidebar.")

st.subheader("Explore")
for row in range(0, len(ui.PAGES), 4):
    cols = st.columns(4)
    for col, (path, title, icon, desc) in zip(cols, ui.PAGES[row:row + 4]):
        with col.container(border=True):
            st.page_link(path, label=f"**{title}**", icon=icon)
            st.caption(desc)

st.subheader("How it works")
steps = [("1 · Extract", "Gemini turns a sentence into a structured fact: entity, attribute, value, "
                         "date, confidence."),
         ("2 · Resolve", "“Server A”, “srv-a” and “the A server” are recognised as one entity."),
         ("3 · Decide", "A transparent rule engine weighs trust, age and context, then picks "
                        "replace, refine, coexist, confirm, reject or dispute."),
         ("4 · Remember & explain", "Nothing is deleted. Every decision is logged with its reason.")]
for col, (t, d) in zip(st.columns(4), steps):
    with col.container(border=True):
        st.markdown(f"**{t}**")
        st.caption(d)
st.caption("The AI only reads the text. Every decision comes from transparent rules, so each "
           "outcome can be explained and tested.")
