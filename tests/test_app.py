from pathlib import Path
import pytest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_smoke(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("MEMORYMESH_DB", ":memory:")
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.sidebar.button(key="load_demo").click().run()
    assert not at.exception
    assert any("DISPUTE" in m.value for m in at.markdown)
    assert int(at.metric[2].value) == 2  # two disputed facts after the demo


def test_counters_update_immediately_after_remember(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("MEMORYMESH_DB", ":memory:")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.sidebar.button(key="load_demo").click().run()
    before = int(at.metric[1].value)  # historical
    at.text_area[0].set_value("Server A migrated to Python 3.13.")
    at.button(key="remember").click().run()
    assert not at.exception
    assert int(at.metric[1].value) == before + 1
    assert any("REPLACE" in m.value for m in at.markdown)


def test_benchmark_tab_runs(monkeypatch):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("MEMORYMESH_DB", ":memory:")
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.button(key="run_bench").click().run()
    assert not at.exception
