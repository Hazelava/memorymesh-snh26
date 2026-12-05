# MemoryMesh: Conflict-Aware Long-Term AI Memory

SpectoV National Hackathon SNH'26 | AI track | Challenge SNH-AI-03 | Solo project

MemoryMesh is a long-term memory for AI agents that does not just store and retrieve. When new
information arrives, it decides whether that information should **replace, refine, coexist with,
confirm, or be rejected** against what it already knows, keeps the old facts as history, and writes
down why it decided what it did.

![Home page](submission/01_home.jpeg)

**Website:** https://memorymesh-snh26-spectov.streamlit.app/ (all visitors share one memory; press "Load sample data" if it looks empty)

**Slides:** [PDF on Google Drive](https://drive.google.com/file/d/1vwRPTY3sFFgDZL4-LSPw-YzbAl3M5Aqu/view) | [PowerPoint file](submission/MemoryMesh_SNH26.pptx)

**Demo video:** https://drive.google.com/file/d/1IKt23dpfRqpaAAlZb3pph6kEdTgMB2Rq/view?usp=sharing

## The problem

Most agent memory is "store, retrieve, generate". Real information is messier: facts go out of date,
sources disagree, the same fact gets repeated, and a value can be true in one environment but not
another. A memory that cannot tell these cases apart will happily give an agent a stale or rumored
answer.

Example: a config file says *Server A runs Python 3.10*. Months later a ticket says *Server A
migrated to 3.12*. Then a chat message says *I think it is on 3.9*. A plain append-only memory
holds three answers. MemoryMesh keeps 3.10 as history, believes 3.12, and rejects the rumor.

## What it does

Every new claim goes through the same path:

```mermaid
flowchart LR
  A["Plain-English input"] --> B["Gemini extractor<br/>text to structured fact"]
  B --> C["Entity resolution<br/>Server A = srv-a"]
  C --> D{"Conflict engine<br/>trust, age, context, rules"}
  D --> E[("SQLite store<br/>bitemporal, never deletes")]
  E --> F["Streamlit UI"]
  E --> G["FastAPI"]
  E --> H["Audit log with reasons"]
```

The AI only reads the text. Every decision comes from a rule engine that can be read, tested and
explained.

### The decisions

| Decision | Meaning |
|---|---|
| add | Nothing known yet; stored as new |
| confirm | Same value again. Confidence rises only if the source is independent |
| replace | A newer, stronger claim supersedes the old one; the old one becomes history |
| modify | The new claim refines the old one (3.12 to 3.12.4) |
| coexist | Same attribute in a different context (production vs staging) |
| reject | A much weaker source contradicts a stronger one; kept in the audit log only |
| dispute | Comparable evidence on both sides, or a tentative claim ("I think..."); a human decides |
| backfill | Information about the past that fills a gap in the timeline |

### Features

- **Time travel (bitemporal):** each fact has the time it was true (`valid_from`, `valid_to`) and the
  time the system learned it (`recorded_at`, `superseded_at`). You can ask what was true on a date,
  and what the memory believed at that time.
- **Source trust:** sources have trust levels (system of record and official config 0.95, documentation
  0.80, engineer and manager 0.70, email 0.60, chat 0.45, unknown 0.40, rumor 0.25). Claims also lose
  weight with age (half-life of 180 days).
- **Hard rules:** an unverified source can never challenge a trusted source's fact, and a hedged claim
  ("I think...") never overwrites a belief by itself.
- **Entity resolution:** "Server A", "srv-a" and "the A server" resolve to one entity.
- **Contexts:** the same attribute can hold different values in different contexts.
- **Dependencies:** if a fact that others rely on changes, the dependent facts are flagged for review.
- **Context-aware retrieval:** an "agent context pack" returns what is currently believed about an
  entity for a context, falls back to global facts (marked as inherited), and lists warnings for
  disputed or stale items.
- **Human review and audit log:** disputes are settled in the UI; every decision is logged with its
  reason.
- **Nothing is deleted:** old and rejected claims stay stored.

## Screens

| | |
|---|---|
| ![Guided demo](submission/02_guided_replace.jpeg) | ![Rejecting a rumor](submission/03_guided_reject.jpeg) |
| ![Memory graph](submission/04_graph.jpeg) | ![Timeline](submission/05_timeline.jpeg) |
| ![Context pack](submission/06_ask_context_pack.jpeg) | ![Conflicts and audit](submission/07_conflicts.jpeg) |

## Run it

Requires Python 3.10 or newer.

```
pip install -r requirements.txt
streamlit run app.py          # web app
uvicorn api:app --reload      # optional REST API, docs at http://localhost:8000/docs
python demo.py                # scripted demo in the terminal
python -m pytest -q           # tests
```

**Gemini (optional):** copy `.env.example` to `.env` and put your key in it. Without a key the app
still runs, but plain-English input uses a small offline parser that only understands simple Python
version sentences. You can always add structured facts by hand. `python check_gemini.py` checks that
your key works.

Pages: Home, Guided demo, Add memory, Memory graph, Timeline, Ask and time travel, Conflicts and
audit, Benchmark. The theme follows the system setting and can be changed from the app menu.

## REST API

`POST /ingest/text`, `POST /ingest/fact`, `GET /current`, `GET /history`, `GET /as_of`,
`GET /context_pack`, `GET /conflicts`, `GET /events`, `GET /explain/{id}`, `POST /resolve/{id}`.
Invalid dates return HTTP 422.

## Benchmark

`python benchmark.py` (or the Benchmark page) compares MemoryMesh with two naive memories on
50 scripted conflict cases (85 questions): *append-all* (returns every value seen) and
*last-write-wins* (returns the newest write). At the time of writing: MemoryMesh 100%, append-all 12%,
last-write-wins 41%. Full table in [BENCHMARK.md](BENCHMARK.md).

![Benchmark](submission/08_benchmark.jpeg)

**Read this honestly:** The 50 cases were scripted by me with AI assistance to exercise what MemoryMesh is designed for, so the
score shows the features work and the baselines lack them. It is not an independent test. The
baselines were given entity resolution and "known on" filtering for free to keep it fair.

## Tools, libraries and AI used

- **Gemini API** (Google AI Studio key): extracts structured facts from plain English at runtime.
  Default model chain: `gemini-3.5-flash-lite`, then `gemini-3.7-flash`, then `gemini-3.8-flash`.
  Busy servers are retried with backoff; if all fail, the offline parser takes over.
- **Python, SQLite** (storage), **Streamlit** (UI), **FastAPI and Uvicorn** (API), **pandas and
  altair** (tables and charts), **Graphviz DOT via Streamlit** (memory graph), **requests**, **pytest**.
- **AI assistants used during development:** Claude (Anthropic) for design discussion and code
  generation, and Google Antigravity for a read-only code review and a few small fixes. I reviewed the
  code, ran the tests, and I can explain how the engine decides.
- The API key is read from a git-ignored `.env`; no secrets are committed.

## Limitations and next steps

- A real update from a somewhat weaker source is flagged for human review, not accepted automatically.
- Entity resolution is rule-based (token matching); harder aliases would need an embedding or LLM step.
- Trust levels and the age half-life are hand-set, not learned.
- Questions are answered through selectors and the context pack, not free-text search.
- Entity lookup is a simple scan of a SQLite table. It is fine for thousands of facts in my own checks,
  but it has not been load tested; an index and a larger database would be the next step.
- If the web app and the API share one database file at the same time, writes could collide.
- Two edge cases are known and left as is: confirming one side of a dispute does not settle it
  automatically, and a human rejection removes that fact from "what we believed then" queries.

## Project layout

```
app.py, ui.py            entry point and shared UI helpers
views/                   one file per page
memorymesh/              engine.py (rules), store.py (SQLite), extractor.py (Gemini),
                         entity.py, trust.py, models.py, scenario.py, viz.py, config.py
api.py                   REST API
benchmark.py             benchmark and baselines
tests/                   58 tests (engine, store, extractor, API, UI pages)
submission/              slides and screenshots
```
