# MemoryMesh: Conflict-Aware Long-Term AI Memory
SNH'26 | Track: AI | Challenge SNH-AI-03 | Solo project

AI agents forget, duplicate and contradict themselves because most memory is just
"store, retrieve, generate". MemoryMesh decides, for every new piece of information,
whether it should **replace, modify, coexist with, confirm or be rejected** against what is
already remembered, and keeps the full reasoning.

## Core ideas
| Idea | How it is implemented |
|---|---|
| Temporal validity | Every fact has `valid_from` / `valid_to`; old facts become *historical*, never deleted |
| Bitemporal history | Also tracks when the system *learned* a fact (`recorded_at`), so `as_of(valid_at, known_at)` answers "what did we believe on date X?" |
| Source provenance | Each fact stores its source and source type; corroborating sources are accumulated |
| Confidence | Source trust x claim confidence, with age-based decay; repeated confirmation raises confidence |
| Contradiction engine | `engine.decide()`: add, confirm, replace, modify, coexist, reject, dispute, backfill, each with a human-readable reason |
| Context | Same attribute in different contexts (production / staging) coexists |
| Dependencies | `depends_on` links; when a parent fact is superseded, dependents are flagged `needs_review` |
| Entity resolution | "Server A", "srv-a", "the A server" resolve to one entity |
| Audit trail | Append-only `events` table records every decision and why |

## Run
    pip install -r requirements.txt
    streamlit run app.py          # web app: home, guided demo, add memory, graph, timeline, time travel, conflicts, benchmark
    uvicorn api:app --reload      # REST API, docs at http://localhost:8000/docs
    python demo.py                # scripted conflicting-information demo in the terminal
    python -m pytest -q           # test suite

## Layout
    app.py                   entry point: sidebar + multipage navigation
    ui.py                    shared helpers and styling
    views/                   one file per page: home, guided_demo, add_memory, graph, timeline,
                             ask, conflicts, benchmark
    .streamlit/config.toml   light theme (white + light blue) and dark theme (indigo / purple)
    memorymesh/models.py     Fact and Decision data model
    memorymesh/engine.py     conflict decision logic (pure, no DB)
    memorymesh/store.py      bitemporal SQLite store + queries
    memorymesh/entity.py     entity resolution
    memorymesh/trust.py      source trust table
    memorymesh/extractor.py  LLM (Gemini) text -> facts, offline fallback
    memorymesh/scenario.py   the scripted conflict scenario (used by the guided demo)
    memorymesh/viz.py        memory-graph builder
    api.py                   FastAPI service
    benchmark.py             MemoryMesh vs naive memories
    tests/                   behaviour and UI tests

**Theme:** the app follows your system setting by default. Change it from the app menu
(top right) > Settings > Theme.

## Status
Built during the SNH'26 build phase (1 to 6 December 2026): conflict engine, bitemporal store, LLM
extractor, Streamlit UI with a guided demo, REST API, benchmark, human review of disputes.

## Using the LLM extractor (Gemini)
    copy .env.example .env      # then paste your key into .env (never commit it)
    python check_gemini.py      # confirms the key and finds a working model
The LLM only extracts claims from text; all keep/replace/reject decisions are made by the
deterministic engine. If the LLM is unavailable the app falls back to a small rule-based extractor.

## Benchmark
`python benchmark.py` (or the Benchmark tab in the app) compares MemoryMesh with two naive memories
on 50 generated conflict cases / 85 questions. Results are in `BENCHMARK.md`.

**Honest caveats**
- The cases were written by the author to exercise what MemoryMesh is designed for, so the score
  shows the capabilities work and the baselines lack them. It is not an independent third-party test.
- Baselines are given entity resolution and "known on" filtering for free to keep the comparison fair.
- Trust scores and decay (180-day half-life) are tunable heuristics (`EngineConfig`), not learned.

## Known limitations / roadmap
- A genuine update from a somewhat weaker source is flagged for human review rather than accepted
  automatically. Unverified sources (rumors) can never challenge a trusted source's fact, and hedged
  claims ("I think...") never overwrite a belief on their own.
- Entity resolution is rule-based (token normalisation); an embedding or LLM resolver would handle
  harder aliases.
- Rejected claims that later gain independent corroboration are not yet promoted automatically.
- Trust is set per source type; learning it from outcomes is future work.
