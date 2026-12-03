import os
import pytest
from memorymesh import MemoryStore, scenario, viz


def test_resolve_keep_rejects_sibling():
    m = MemoryStore()
    m.ingest("db", "region", "us", source_type="engineer", valid_from="2026-05-01")
    m.ingest("db", "region", "eu", source_type="engineer", valid_from="2026-05-01")
    a, b = m.conflicts()
    m.resolve(b.id, keep=True)
    assert m.get(b.id).status == "current" and m.get(a.id).status == "rejected"
    assert m.conflicts() == [] and m.events()[-1]["action"] == "resolve"


def test_resolve_reject_restores_other_side():
    m = MemoryStore()
    m.ingest("db", "region", "us", source_type="engineer", valid_from="2026-05-01")
    m.ingest("db", "region", "eu", source_type="engineer", valid_from="2026-05-01")
    a, b = m.conflicts()
    m.resolve(b.id, keep=False)
    assert m.get(b.id).status == "rejected" and m.get(a.id).status == "current"


def test_resolve_needs_review_keep():
    m = MemoryStore()
    steps = scenario.run(m)
    flagged = [f for f in m.conflicts() if f.status == "needs_review"][0]
    m.resolve(flagged.id, keep=True)
    assert m.get(flagged.id).status == "current"


def test_scenario_produces_every_action_type():
    acts = {d.action for _, _, d in scenario.run(MemoryStore())}
    assert acts == {"add", "confirm", "replace", "reject", "coexist", "modify", "backfill", "dispute"}


def test_graph_dot_renders():
    m = MemoryStore()
    scenario.run(m)
    dot = viz.graph_dot(m.all_facts())
    assert dot.startswith("digraph") and "superseded by" in dot and "depends on" in dot


def test_api_flow(tmp_path, monkeypatch):
    pytest.importorskip("fastapi"); pytest.importorskip("httpx")
    monkeypatch.setenv("MEMORYMESH_DB", str(tmp_path / "t.db"))
    import importlib, api
    importlib.reload(api)
    from fastapi.testclient import TestClient
    c = TestClient(api.app)
    r = c.post("/ingest/fact", json={"entity": "Server A", "attribute": "python version",
                                      "value": "3.10", "source_type": "official_config",
                                      "valid_from": "2025-01-10"})
    assert r.json()["decision"]["action"] == "add"
    r = c.post("/ingest/fact", json={"entity": "srv-a", "attribute": "python version",
                                      "value": "3.12", "source_type": "engineer",
                                      "valid_from": "2026-03-01"})
    assert r.json()["decision"]["action"] == "replace"
    cur = c.get("/current", params={"entity": "Server A", "attribute": "python version"}).json()
    assert [f["value"] for f in cur] == ["3.12"]
    old = c.get("/as_of", params={"entity": "Server A", "attribute": "python version",
                                  "valid_at": "2025-06-01"}).json()
    assert [f["value"] for f in old] == ["3.10"]
    assert c.get("/explain/9999").status_code == 404

    cp = c.get("/context_pack", params={"entity": "Server A", "context": "staging"})
    assert cp.status_code == 200
    assert cp.json()["facts"][0]["value"] == "3.12" and cp.json()["facts"][0]["inherited"] is True

    assert c.post("/ingest/fact", json={"entity": "A", "attribute": "b", "value": "c",
                                        "valid_from": "not-a-date"}).status_code == 422
    assert c.post("/ingest/text", json={"text": "Server A runs Python 3.12",
                                        "valid_from": "2026-99-99"}).status_code == 422
    assert c.get("/as_of", params={"entity": "Server A", "attribute": "python version",
                                   "valid_at": "bad"}).status_code == 422
    assert c.get("/as_of", params={"entity": "Server A", "attribute": "python version",
                                   "valid_at": "2026-01-01", "known_at": "bad"}).status_code == 422


def test_context_pack_inheritance_warnings_and_exclusions():
    m = MemoryStore()
    m.ingest("Server A", "python version", "3.10", source_type="official_config",
             valid_from="2025-01-10", recorded_at="2025-01-10T09:00:00")
    m.ingest("Server A", "python version", "3.12", source_type="engineer",
             valid_from="2026-03-01", recorded_at="2026-03-02T10:00:00")
    m.ingest("Server A", "python version", "3.9", source_type="rumor",
             valid_from="2026-03-05", recorded_at="2026-03-05T10:00:00")
    m.ingest("Server A", "python version", "3.11", context="staging",
             source_type="engineer", valid_from="2026-03-10")
    m.ingest("Server A", "owner", "Asha", source_type="documentation", valid_from="2025-01-01")
    m.ingest("Server A", "region", "us-east", source_type="engineer", valid_from="2026-05-01")
    m.ingest("Server A", "region", "eu-west", source_type="engineer", valid_from="2026-05-01")

    pack = m.context_pack("srv-a", "staging")
    by_attr = {}
    for f in pack["facts"]:
        by_attr.setdefault(f["attribute"], []).append(f)

    assert [f["value"] for f in by_attr["python version"]] == ["3.11"]
    assert by_attr["python version"][0]["inherited"] is False
    assert [f["value"] for f in by_attr["owner"]] == ["Asha"]
    assert by_attr["owner"][0]["inherited"] is True
    assert {f["value"] for f in by_attr["region"]} == {"us-east", "eu-west"}
    assert all(f["inherited"] is True for f in by_attr["region"])
    assert len(pack["warnings"]) == 2
    assert all(f["status"] not in ("historical", "rejected") for f in pack["facts"])
