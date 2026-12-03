import streamlit as st

import ui

store = ui.get_store()
c = ui.counts(store)

st.markdown("""
<div class="mm-hero">
  <h1>MemoryMesh</h1>
  <p><b>AI memory that knows what is true now, what used to be true, and who said so.</b></p>
  <p>Most agent memory just stores and retrieves. MemoryMesh decides whether new information should
  <i>replace, refine, coexist with, confirm or be rejected</i> against what it already knows, and
  explains every decision.</p>
  <span class="mm-pill">⏱ Time-aware</span><span class="mm-pill">🔗 Source-tracked</span>
  <span class="mm-pill">🧾 Explainable</span><span class="mm-pill">👤 Human-in-the-loop</span>
</div>
""", unsafe_allow_html=True)

h1, h2, _ = st.columns([1.4, 1.1, 2.5])
if h1.button("▶ Start the guided demo", type="primary", key="hero_demo", **ui.stretch(st.button)):
    st.switch_page("views/guided_demo.py")
if h2.button("Ask the memory", key="hero_ask", **ui.stretch(st.button)):
    st.switch_page("views/ask.py")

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
explore = [p for p in ui.PAGES if p[0] != "views/guided_demo.py"]
for row in range(0, len(explore), 3):
    cols = st.columns(3)
    for idx, (col, (path, title, icon, desc)) in enumerate(zip(cols, explore[row:row + 3]), start=row):
        with col.container(border=True, key=f"mm_explore_{idx}"):
            st.markdown(f"**{icon} {title}**")
            st.caption(desc)
            st.page_link(path, label="Open →")

st.subheader("How it works")
steps = [("Extract", "Gemini turns a sentence into a structured fact: entity, attribute, value, "
                     "date, confidence."),
         ("Resolve", "“Server A”, “srv-a” and “the A server” are recognised as one entity."),
         ("Decide", "A transparent rule engine weighs trust, age and context, then picks "
                    "replace, refine, coexist, confirm, reject or dispute."),
         ("Remember & explain", "Nothing is deleted. Every decision is logged with its reason.")]
flow_parts = []
for n, (t, d) in enumerate(steps, start=1):
    if n > 1:
        flow_parts.append('<div class="mm-arrow" aria-hidden="true">→</div>')
    flow_parts.append(
        f'<div class="mm-step">'
        f'<div class="mm-step-head"><span class="mm-num">{n}</span><span>{t}</span></div>'
        f'<p class="mm-step-desc">{d}</p>'
        f'</div>'
    )
st.markdown(f'<div class="mm-flow">{"".join(flow_parts)}</div>', unsafe_allow_html=True)
st.caption("The AI only reads the text. Every decision comes from transparent rules, so each "
           "outcome can be explained and tested.")
