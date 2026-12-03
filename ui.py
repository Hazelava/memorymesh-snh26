"""Shared helpers for every MemoryMesh page."""
from __future__ import annotations

import inspect
import os

import pandas as pd
import streamlit as st

from memorymesh import MemoryStore

ICON = {"add": "➕", "confirm": "✅", "replace": "🔄", "modify": "✏️", "coexist": "🧩",
        "reject": "⛔", "dispute": "⚠️", "backfill": "⏪", "resolve": "👤"}
HELP = {"add": "New memory", "confirm": "Same fact again (confidence rises only if the source is independent)",
        "replace": "Newer / stronger fact; old one kept as history",
        "modify": "Refinement of the old fact", "coexist": "Different context, both kept",
        "reject": "Much weaker source contradicts a strong one; audit log only",
        "dispute": "Comparable evidence, or a tentative claim; needs a human",
        "backfill": "Fills a gap in the past timeline", "resolve": "Settled by a human"}

# (file, title, icon, one-line description)
PAGES = [
    ("views/guided_demo.py", "Guided demo", "🎬", "Watch 10 conflicting inputs resolve, one step at a time."),
    ("views/add_memory.py", "Add memory", "➕", "Type a sentence in plain English and see what the memory decides."),
    ("views/graph.py", "Memory graph", "🕸", "See facts, history and dependencies as a colour-coded map."),
    ("views/timeline.py", "Timeline", "📅", "When each value was true, bar by bar."),
    ("views/ask.py", "Ask & time travel", "🔎", "What do we believe now? What did we believe on a past date?"),
    ("views/conflicts.py", "Conflicts & audit", "⚠️", "Settle disputes and read every decision ever made."),
    ("views/benchmark.py", "Benchmark", "📊", "MemoryMesh vs naive memory on 50 scripted conflict cases."),
]

CSS = """
<style>
.block-container { padding-top: 2.4rem; max-width: 1180px; }
.mm-hero { padding: 2.2rem 2.2rem 1.8rem; border-radius: 22px; margin-bottom: 1.4rem;
  border: 1px solid rgba(128,128,128,.28);
  background: linear-gradient(135deg, rgba(120,119,255,.22), rgba(56,189,248,.16)); }
.mm-hero h1 { margin: 0 0 .5rem 0; font-size: 2.7rem; line-height: 1.1; }
.mm-hero p { margin: .25rem 0 .7rem 0; font-size: 1.1rem; opacity: .92; max-width: 52rem; }
.mm-pill { display: inline-block; padding: .2rem .8rem; border-radius: 999px; margin: .15rem .4rem .15rem 0;
  border: 1px solid rgba(128,128,128,.4); font-size: .88rem; }
[class*="st-key-mm_explore_"] {
  min-height: 10.5rem; border-radius: .5rem;
  transition: border-color .18s ease, background-color .18s ease, transform .18s ease; }
[class*="st-key-mm_explore_"]:hover {
  border-color: var(--primary-color) !important;
  background-color: rgba(120,119,255,.08); transform: translateY(-2px); }
[class*="st-key-mm_explore_"]:hover > [data-testid="stVerticalBlock"] {
  border-color: var(--primary-color) !important; }
[class*="st-key-mm_explore_"] [data-testid="stPageLink-NavLink"] {
  display: inline-flex !important; width: auto !important; padding: .28rem .9rem !important;
  margin-top: .35rem; border-radius: 999px !important;
  border: 1px solid var(--primary-color); background-color: var(--background-color);
  transition: background-color .15s ease, border-color .15s ease; }
[class*="st-key-mm_explore_"] [data-testid="stPageLink-NavLink"] span,
[class*="st-key-mm_explore_"] [data-testid="stPageLink-NavLink"] p {
  font-weight: 600 !important; color: var(--primary-color) !important;
  transition: transform .15s ease; }
[class*="st-key-mm_explore_"] [data-testid="stPageLink-NavLink"]:hover {
  background-color: rgba(120,119,255,.18) !important;
  background-color: color-mix(in srgb, var(--primary-color) 16%, var(--background-color)) !important; }
[class*="st-key-mm_explore_"] [data-testid="stPageLink-NavLink"]:hover span {
  transform: translateX(3px); }
.mm-flow { display: flex; align-items: flex-start; gap: .75rem; padding: .85rem 0 .4rem; }
.mm-step { flex: 1 1 0; min-width: 0; }
.mm-step-head { display: flex; align-items: center; gap: .55rem; margin-bottom: .35rem;
  font-weight: 600; font-size: 1rem; }
.mm-num { display: inline-flex; align-items: center; justify-content: center; width: 1.75rem;
  height: 1.75rem; border-radius: 999px; border: 1.5px solid var(--primary-color);
  background: rgba(120,119,255,.14); font-size: .88rem; font-weight: 700; flex-shrink: 0; }
.mm-step-desc { font-size: .88rem; line-height: 1.45; opacity: .82; margin: 0; }
.mm-arrow { align-self: center; font-size: 1.25rem; opacity: .45; padding-top: .15rem;
  user-select: none; flex-shrink: 0; }
@media (max-width: 768px) {
  .mm-flow { flex-wrap: wrap; }
  .mm-step { flex: 1 1 100%; }
  .mm-arrow { display: none; }
}
</style>
"""


@st.cache_resource
def get_store() -> MemoryStore:
    return MemoryStore(os.environ.get("MEMORYMESH_DB", "memorymesh.db"))


def stretch(fn) -> dict:
    """Full-width kwarg that works on old and new Streamlit."""
    return {"width": "stretch"} if "width" in inspect.signature(fn).parameters \
        else {"use_container_width": True}


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def clear_views() -> None:
    for k in ("story", "last", "bench"):
        st.session_state.pop(k, None)


def counts(store) -> dict:
    facts = store.all_facts()
    keys = ("current", "historical", "disputed", "needs_review", "rejected")
    return {k: sum(1 for f in facts if f.status == k) for k in keys}


def entity_options(store) -> dict:
    out = {}
    for f in store.all_facts():
        out.setdefault(f.entity, f.display_entity)
    return out


def header(icon: str, title: str, sub: str) -> None:
    st.title(f"{icon} {title}")
    st.caption(sub)


def require_memory(store) -> None:
    """Friendly empty state; stops the page if there is nothing to show."""
    if not store.all_facts():
        st.info("Memory is empty. Start with the **Guided demo**, or press **Load demo scenario** "
                "in the sidebar.")
        st.page_link("views/guided_demo.py", label="Open the guided demo", icon="🎬") \
            if _has_nav() else None
        st.stop()


def _has_nav() -> bool:
    try:
        return bool(st.session_state.get("_nav_ready", False))
    except Exception:
        return False


def show_decision(title: str, d) -> None:
    st.markdown(f"**{ICON.get(d.action, '•')} {d.action.upper()}** &nbsp;·&nbsp; {title}")
    st.caption(d.reason)
    if d.scores.get("new_score") is not None:
        st.caption(f"Trust scores: new claim {d.scores['new_score']} vs existing "
                   f"{d.scores.get('old_score')}")
    if d.flagged_ids:
        st.warning(f"Dependent fact(s) {d.flagged_ids} flagged for review, because they relied on "
                   f"a fact that just changed.")


def facts_table(facts) -> pd.DataFrame:
    return pd.DataFrame([{
        "id": f.id, "entity": f.display_entity, "attribute": f.attribute, "value": f.value,
        "context": f.context, "status": f.status, "valid from": f.valid_from,
        "valid to": f.valid_to or "now", "confidence": round(f.confidence, 2),
        "source": f.source, "also confirmed by": ", ".join(f.corroborated_by),
        "why": f.reason} for f in facts])
