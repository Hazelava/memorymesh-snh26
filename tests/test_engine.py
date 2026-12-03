import pytest
from memorymesh import MemoryStore
from memorymesh.entity import normalize_entity


@pytest.fixture
def m():
    return MemoryStore()


def seed(m):
    return m.ingest("Server A", "python version", "3.10", source="config.yaml",
                    source_type="official_config", valid_from="2025-01-10",
                    recorded_at="2025-01-10T09:00:00")[0]


def test_entity_resolution():
    assert normalize_entity("Server A") == normalize_entity("srv-a") == normalize_entity("the A server")


def test_add_new(m):
    f, d = m.ingest("Server A", "python version", "3.10", source_type="official_config")
    assert d.action == "add" and f.status == "current"


def test_replace_closes_old_as_historical(m):
    old = seed(m)
    _, d = m.ingest("Server A", "python version", "3.12", source="ticket", source_type="engineer",
                    valid_from="2026-03-01", recorded_at="2026-03-02T10:00:00")
    assert d.action == "replace"
    assert [f.value for f in m.current("server a", "python version")] == ["3.12"]
    o = m.get(old.id)
    assert o.status == "historical" and o.valid_to == "2026-03-01"


def test_confirm_via_alias_boosts_confidence(m):
    old = seed(m)
    _, d = m.ingest("srv-a", "python version", "3.10", source="docs", source_type="documentation",
                    valid_from="2025-02-01")
    assert d.action == "confirm"
    assert m.get(old.id).confidence > 0.8 and "docs" in m.get(old.id).corroborated_by


def test_reject_weak_source(m):
    seed(m)
    f, d = m.ingest("the A server", "python version", "3.9", source="slack rumor",
                    source_type="rumor", valid_from="2025-03-01")
    assert d.action == "reject" and f.status == "rejected"
    assert [x.value for x in m.current("server a", "python version")] == ["3.10"]


def test_stale_strong_source_loses_to_newer_engineer(m):
    seed(m)  # 2025-01-10 config
    _, d = m.ingest("Server A", "python version", "3.12", source_type="engineer",
                    valid_from="2026-03-01")
    assert d.action == "replace"  # 14 months of staleness decay


def test_coexist_other_context(m):
    seed(m)
    _, d = m.ingest("Server A", "python version", "3.11", context="staging",
                    source_type="engineer", valid_from="2025-05-01")
    assert d.action == "coexist"
    assert len(m.current("server a", "python version")) == 2


def test_modify_refinement(m):
    seed(m)
    _, d = m.ingest("Server A", "python version", "3.10.4", source_type="engineer",
                    valid_from="2025-06-01")
    assert d.action == "modify"
    assert [f.value for f in m.current("server a", "python version")] == ["3.10.4"]


def test_less_specific_restatement_is_confirm(m):
    m.ingest("Server A", "python version", "3.10.4", source_type="engineer", valid_from="2025-01-01")
    _, d = m.ingest("Server A", "python version", "3.10", source_type="documentation", valid_from="2025-02-01")
    assert d.action == "confirm"


def test_dispute_same_day_similar_trust(m):
    m.ingest("db main", "primary region", "us-east", source_type="engineer", valid_from="2026-05-01")
    _, d = m.ingest("db main", "primary region", "eu-west", source_type="engineer", valid_from="2026-05-01")
    assert d.action == "dispute"
    assert {f.status for f in m.conflicts()} == {"disputed"}


def test_backfill_gap_in_history(m):
    seed(m)
    f, d = m.ingest("Server A", "python version", "3.8", source_type="documentation",
                    valid_from="2023-01-01")
    assert d.action == "backfill" and f.status == "historical" and f.valid_to == "2025-01-10"
    assert [x.value for x in m.current("server a", "python version")] == ["3.10"]


def test_past_contradiction_with_weak_source_rejected(m):
    seed(m)
    m.ingest("Server A", "python version", "3.12", source_type="engineer", valid_from="2026-03-01")
    _, d = m.ingest("Server A", "python version", "3.7", source_type="rumor", valid_from="2025-06-01")
    assert d.action == "reject"


def test_dependency_flagged_when_parent_superseded(m):
    parent = seed(m)
    child, _ = m.ingest("app-x", "build target", "py310 wheels", source_type="engineer",
                        valid_from="2025-02-01", depends_on=[parent.id])
    _, d = m.ingest("Server A", "python version", "3.12", source_type="engineer",
                    valid_from="2026-03-01")
    assert d.flagged_ids == [child.id]
    assert m.get(child.id).status == "needs_review"


def test_time_travel_valid_time(m):
    seed(m)
    m.ingest("Server A", "python version", "3.12", source_type="engineer",
             valid_from="2026-03-01", recorded_at="2026-03-02T10:00:00")
    assert m.as_of("server a", "python version", "2025-06-01")[0].value == "3.10"
    assert m.as_of("server a", "python version", "2026-06-01")[0].value == "3.12"


def test_time_travel_transaction_time(m):
    """On 2026-02-15 we did not yet know about the March migration."""
    seed(m)
    m.ingest("Server A", "python version", "3.12", source_type="engineer",
             valid_from="2026-03-01", recorded_at="2026-03-02T10:00:00")
    believed_then = m.as_of("server a", "python version", "2026-04-01", known_at="2026-02-15")
    assert [f.value for f in believed_then] == ["3.10"]
    believed_now = m.as_of("server a", "python version", "2026-04-01")
    assert [f.value for f in believed_now] == ["3.12"]


def test_nothing_is_deleted_and_audit_log_complete(m):
    seed(m)
    m.ingest("Server A", "python version", "3.9", source_type="rumor", valid_from="2025-03-01")
    assert len(m.history("server a", "python version", include_rejected=True)) == 2
    assert [e["action"] for e in m.events()] == ["add", "reject"]


def test_time_travel_works_with_automatic_timestamps(m):
    """Facts saved without an explicit recorded_at use aware UTC timestamps."""
    m.ingest("Server A", "python version", "3.10", source_type="official_config", valid_from="2025-01-10")
    res = m.as_of("server a", "python version", "2025-06-01", known_at="2099-01-01")
    assert [f.value for f in res] == ["3.10"]


def test_plausible_update_from_slightly_weaker_source_is_flagged_not_discarded(m):
    seed(m)  # official config 2025-01-10
    f, d = m.ingest("Server A", "python version", "3.12", source_type="engineer",
                    confidence=0.7, valid_from="2025-01-25")
    assert d.action == "dispute" and f.status == "disputed"
    assert len(m.conflicts()) == 2  # a human can now decide


def test_rumor_is_still_rejected_outright(m):
    seed(m)
    _, d = m.ingest("Server A", "python version", "3.9", source_type="rumor", valid_from="2025-01-25")
    assert d.action == "reject"


def test_tentative_claim_never_silently_replaces_a_belief(m):
    seed(m)
    f, d = m.ingest("Server A", "python version", "3.12", source_type="engineer",
                    confidence=0.5, valid_from="2026-03-01")
    assert d.action == "dispute" and f.status == "disputed"
    assert "3.10" in [x.value for x in m.current("server a", "python version")]


def test_firm_claim_with_same_score_logic_still_replaces(m):
    seed(m)
    _, d = m.ingest("Server A", "python version", "3.12", source_type="engineer",
                    confidence=0.9, valid_from="2026-03-01")
    assert d.action == "replace"


def test_same_source_repeating_itself_does_not_raise_confidence(m):
    f0 = seed(m)
    _, d = m.ingest("Server A", "python version", "3.10", source="config.yaml",
                    source_type="official_config", valid_from="2025-02-01")
    assert d.action == "confirm" and d.scores["independent"] is False
    assert m.get(f0.id).confidence == 0.8 and m.get(f0.id).corroborated_by == []


def test_reset_restarts_ids(m):
    seed(m)
    m.reset()
    assert seed(m).id == 1


def test_old_trusted_fact_cannot_be_overwritten_by_a_rumor_however_stale(m):
    seed(m)  # official config, 2025-01-10, now very stale
    f, d = m.ingest("Server A", "python version", "3.9", source_type="rumor",
                    valid_from="2026-12-01")
    assert d.action == "reject" and f.status == "rejected"
    assert [x.value for x in m.current("server a", "python version")] == ["3.10"]
