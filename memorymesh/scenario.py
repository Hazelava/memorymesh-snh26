"""The scripted conflicting-information scenario, shared by demo.py, the app and the guided demo."""

STEPS = [
    dict(title="Config says Server A runs Python 3.10",
         why="First fact. Nothing to compare against, so it is simply stored, with its source and trust level.",
         entity="Server A", attribute="python version", value="3.10",
         kw=dict(source="config.yaml", source_type="official_config", valid_from="2025-01-10",
                 recorded_at="2025-01-10T09:00:00")),
    dict(title="app-x builds for Server A's Python (depends on fact #1)",
         why="A second system whose build depends on fact #1. Remember this link; it matters in step 4.",
         entity="app-x", attribute="build target", value="py310 wheels", dep_step=0,
         kw=dict(source="README", source_type="documentation", valid_from="2025-02-01",
                 recorded_at="2025-02-01T09:00:00")),
    dict(title="Wiki repeats it using the alias 'srv-a' (entity resolution)",
         why="Same fact from another source, written with an alias. Entity resolution matches it to "
             "Server A, and the agreement raises confidence.",
         entity="srv-a", attribute="python version", value="3.10",
         kw=dict(source="wiki", source_type="documentation", valid_from="2025-04-01",
                 recorded_at="2025-04-01T09:00:00")),
    dict(title="Ticket: Server A migrated to 3.12",
         why="A newer claim from an engineer. The old config has aged, so the new claim wins and 3.10 "
             "moves into history, not the bin. Anything that depended on 3.10 gets flagged.",
         entity="Server A", attribute="python version", value="3.12",
         kw=dict(source="ticket INFRA-482", source_type="engineer", valid_from="2026-03-01",
                 recorded_at="2026-03-02T10:00:00")),
    dict(title="Rumor in chat: 'the A server is on 3.9'",
         why="A gossip-level source contradicts a trusted fact. Too weak to accept, so it is rejected "
             "but kept in the audit log.",
         entity="the A server", attribute="python version", value="3.9",
         kw=dict(source="#random chat", source_type="rumor", valid_from="2026-03-05",
                 recorded_at="2026-03-05T18:00:00")),
    dict(title="Staging copy runs 3.11 (different context)",
         why="Same attribute, different environment. Not a conflict at all, so both values are kept.",
         entity="Server A", attribute="python version", value="3.11",
         kw=dict(context="staging", source="deploy log", source_type="engineer",
                 valid_from="2026-03-10", recorded_at="2026-03-10T11:00:00")),
    dict(title="System of record reports exact version 3.12.4 (refinement)",
         why="A more precise reading of the same fact. It refines 3.12 instead of contradicting it.",
         entity="Server A", attribute="python version", value="3.12.4",
         kw=dict(source="pip freeze", source_type="system_of_record", valid_from="2026-04-01",
                 recorded_at="2026-04-01T08:00:00")),
    dict(title="Old audit: Server A used 3.8 back in 2023 (fills a gap)",
         why="Information about the past that arrives late. It fills a gap in the timeline without "
             "touching what is true now.",
         entity="Server A", attribute="python version", value="3.8",
         kw=dict(source="old audit", source_type="documentation", valid_from="2023-01-01",
                 recorded_at="2026-04-02T08:00:00")),
    dict(title="Engineer 1: DB primary region is us-east",
         why="A fresh fact about a different system.",
         entity="db main", attribute="primary region", value="us-east",
         kw=dict(source="engineer 1", source_type="engineer", valid_from="2026-05-01",
                 recorded_at="2026-05-01T08:00:00")),
    dict(title="Engineer 2 disagrees: eu-west (same day)",
         why="Two equally trusted sources disagree on the same day. The system refuses to guess and "
             "asks a human.",
         entity="db main", attribute="primary region", value="eu-west",
         kw=dict(source="engineer 2", source_type="engineer", valid_from="2026-05-01",
                 recorded_at="2026-05-01T09:00:00")),
]


def apply(store, step: dict, ids: dict):
    """Applies one scenario step. `ids` maps step index -> stored fact id (for dependencies)."""
    kw = dict(step["kw"])
    if step.get("dep_step") is not None:
        kw["depends_on"] = [ids[step["dep_step"]]]
    return store.ingest(step["entity"], step["attribute"], step["value"], **kw)


def run(store):
    """Loads the whole scenario. Returns [(title, fact, decision), ...]."""
    ids, out = {}, []
    for i, step in enumerate(STEPS):
        fact, d = apply(store, step, ids)
        ids[i] = fact.id
        out.append((step["title"], fact, d))
    return out
