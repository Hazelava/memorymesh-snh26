"""The scripted conflicting-information scenario, shared by demo.py and the web app."""


def run(store):
    """Loads the scenario into `store`. Returns [(title, fact, decision), ...]."""
    steps = []

    def go(title, *args, **kw):
        fact, d = store.ingest(*args, **kw)
        steps.append((title, fact, d))
        return fact

    f1 = go("Config says Server A runs Python 3.10", "Server A", "python version", "3.10",
            source="config.yaml", source_type="official_config", valid_from="2025-01-10",
            recorded_at="2025-01-10T09:00:00")
    go("app-x builds for Server A's Python (depends on fact #1)", "app-x", "build target",
       "py310 wheels", source="README", source_type="documentation", valid_from="2025-02-01",
       recorded_at="2025-02-01T09:00:00", depends_on=[f1.id])
    go("Wiki repeats it using the alias 'srv-a' (entity resolution)", "srv-a", "python version",
       "3.10", source="wiki", source_type="documentation", valid_from="2025-04-01",
       recorded_at="2025-04-01T09:00:00")
    go("Ticket: Server A migrated to 3.12", "Server A", "python version", "3.12",
       source="ticket INFRA-482", source_type="engineer", valid_from="2026-03-01",
       recorded_at="2026-03-02T10:00:00")
    go("Rumor in chat: 'the A server is on 3.9'", "the A server", "python version", "3.9",
       source="#random chat", source_type="rumor", valid_from="2026-03-05",
       recorded_at="2026-03-05T18:00:00")
    go("Staging copy runs 3.11 (different context)", "Server A", "python version", "3.11",
       context="staging", source="deploy log", source_type="engineer", valid_from="2026-03-10",
       recorded_at="2026-03-10T11:00:00")
    go("System of record reports exact version 3.12.4 (refinement)", "Server A",
       "python version", "3.12.4", source="pip freeze", source_type="system_of_record",
       valid_from="2026-04-01", recorded_at="2026-04-01T08:00:00")
    go("Old audit: Server A used 3.8 back in 2023 (fills a gap)", "Server A", "python version",
       "3.8", source="old audit", source_type="documentation", valid_from="2023-01-01",
       recorded_at="2026-04-02T08:00:00")
    go("Engineer 1: DB primary region is us-east", "db main", "primary region", "us-east",
       source="engineer 1", source_type="engineer", valid_from="2026-05-01",
       recorded_at="2026-05-01T08:00:00")
    go("Engineer 2 disagrees: eu-west (same day)", "db main", "primary region", "eu-west",
       source="engineer 2", source_type="engineer", valid_from="2026-05-01",
       recorded_at="2026-05-01T09:00:00")
    return steps
