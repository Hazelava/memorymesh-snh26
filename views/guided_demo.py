import streamlit as st

import ui
from memorymesh import scenario

store = ui.get_store()
ui.header("🎬", "Guided demo", "Step through the same 10 inputs one at a time and see why the memory "
          "decides what it does. Start replays them from an empty memory, so nothing gets duplicated.")


def belief(entity, attribute, context):
    vals = sorted(f.value for f in store.current(entity, attribute, context))
    return ", ".join(vals) if vals else "nothing yet"


story = st.session_state.get("story")
total = len(scenario.STEPS)
b1, b2, _ = st.columns([1, 1.3, 3])
if b1.button("▶ Start / restart", key="story_start", type="primary"):
    store.reset()
    ui.clear_views()
    st.session_state["story"] = story = {"i": 0, "ids": {}, "log": []}
if story and story["i"] < total:
    if b2.button(f"Next: step {story['i'] + 1} of {total}", key="story_next"):
        step = scenario.STEPS[story["i"]]
        ctx = step["kw"].get("context", "global")
        before = belief(step["entity"], step["attribute"], ctx)
        fact, d = scenario.apply(store, step, story["ids"])
        story["ids"][story["i"]] = fact.id
        story["log"].append({
            "n": story["i"] + 1, "title": step["title"], "why": step["why"], "decision": d,
            "claim": f"{step['entity']} · {step['attribute']} = {step['value']}"
                     + (f" ({ctx})" if ctx != "global" else ""),
            "source": step["kw"]["source"], "stype": step["kw"]["source_type"],
            "trust": fact.trust, "before": before,
            "after": belief(step["entity"], step["attribute"], ctx)})
        story["i"] += 1

if not story:
    if store.all_facts():
        st.info("Sample data is already loaded. Press Start to replay it step by step "
                "(this clears memory first).")
    else:
        st.info("👋 Press **Start / restart**, then **Next** to step through the story.")
else:
    st.progress(story["i"] / total, text=f"Step {story['i']} of {total}")
    if story["i"] == total:
        st.success("Story complete. Explore the **Memory graph**, **Timeline** and **Ask & time "
                   "travel** pages, and settle the open disputes under **Conflicts & audit**.")
    for item in reversed(story["log"]):
        with st.expander(f"Step {item['n']}: {item['title']}", expanded=item is story["log"][-1]):
            st.markdown(f"**Incoming claim:** `{item['claim']}` from **{item['source']}** "
                        f"({item['stype']}, trust {item['trust']})")
            st.caption(item["why"])
            ui.show_decision("Decision", item["decision"])
            if item["before"] != item["after"]:
                st.markdown(f"**Belief changed:** {item['before']} → **{item['after']}**")
            else:
                st.markdown(f"**Belief unchanged:** {item['after']}")
