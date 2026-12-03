"""UI tests: the entry point (home + sidebar) and every page rendered on its own."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
VIEWS = sorted(p.name for p in (ROOT / "views").glob("*.py") if p.name != "home.py")  # home is tested via app.py


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    st = pytest.importorskip("streamlit")
    monkeypatch.setenv("MEMORYMESH_DB", ":memory:")
    monkeypatch.setenv("MEMORYMESH_NO_DOTENV", "1")   # tests never touch your real API key
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()


def app(rel="app.py"):
    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(str(ROOT / rel), default_timeout=60)


def test_home_renders_with_five_counters():
    at = app().run()
    assert not at.exception
    assert len(at.metric) == 5 and all(m.value == "0" for m in at.metric)


def test_load_demo_updates_home_counters_immediately():
    at = app().run()
    at.sidebar.button(key="load_demo").click().run()
    assert not at.exception
    vals = [int(m.value) for m in at.metric]
    assert vals == [2, 3, 2, 1, 1]       # believed, historical, disputed, needs review, rejected


@pytest.mark.parametrize("view", VIEWS)
def test_every_page_renders_on_empty_memory(view):
    at = app(f"views/{view}").run()
    assert not at.exception


def test_guided_demo_walks_all_ten_steps():
    at = app("views/guided_demo.py").run()
    at.button(key="story_start").click().run()
    for _ in range(10):
        at.button(key="story_next").click().run()
        assert not at.exception
    assert at.session_state["story"]["i"] == 10
    assert any("Story complete" in s.value for s in at.success)
    assert any("DISPUTE" in m.value for m in at.markdown)


def test_add_memory_and_same_source_repeat_is_not_extra_evidence():
    at = app("views/add_memory.py").run()
    at.text_area[0].set_value("Server A runs Python 3.14.")
    at.button(key="remember").click().run()
    assert not at.exception and any("ADD" in m.value for m in at.markdown)
    at.button(key="remember").click().run()          # same sentence, same source again
    assert any("CONFIRM" in m.value for m in at.markdown)
    assert any("not independent evidence" in c.value for c in at.caption)


def test_pages_work_after_demo_is_loaded():
    from memorymesh import scenario
    at = app("views/ask.py").run()                    # creates the shared store
    import ui
    scenario.run(ui.get_store())
    for view in ("graph.py", "timeline.py", "ask.py", "conflicts.py"):
        a = app(f"views/{view}").run()
        assert not a.exception, view


def test_benchmark_page_runs():
    at = app("views/benchmark.py").run()
    at.button(key="run_bench").click().run()
    assert not at.exception


def test_ask_page_context_selector_and_context_pack():
    from memorymesh import scenario
    at = app("views/ask.py").run()
    import ui
    scenario.run(ui.get_store())
    a = app("views/ask.py").run()
    assert not a.exception
    assert any("Agent context pack" in s.value for s in a.subheader)
    a.selectbox(key="q_ctx").set_value("staging").run()
    assert not a.exception
    assert any("3.11" in s.value for s in a.success)
