"""REST API.  Run:  uvicorn api:app --reload      Docs: http://localhost:8000/docs"""
import os
from dataclasses import asdict
from datetime import date, datetime
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from memorymesh import MemoryStore, extractor

app = FastAPI(title="MemoryMesh API", version="1.0",
              description="Conflict-aware long-term memory: temporal, provenance-tracked, explainable.")
store = MemoryStore(os.environ.get("MEMORYMESH_DB", "memorymesh.db"))


class TextIn(BaseModel):
    text: str
    source: str = "api"
    source_type: str = "unknown"
    valid_from: Optional[str] = None


class FactIn(BaseModel):
    entity: str
    attribute: str
    value: str
    context: str = "global"
    source: str = "api"
    source_type: str = "unknown"
    confidence: float = 0.8
    valid_from: Optional[str] = None
    depends_on: list = []


def _out(fact, d):
    return {"fact": asdict(fact), "decision": asdict(d)}


def _validate_iso(value: Optional[str], field: str) -> Optional[str]:
    if value is None:
        return None
    try:
        if len(value) == 10:
            date.fromisoformat(value)
        else:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise HTTPException(422, f"Invalid ISO date for '{field}': {value!r}")
    return value


@app.post("/ingest/text")
def ingest_text(body: TextIn):
    _validate_iso(body.valid_from, "valid_from")
    r = extractor.ingest_text(store, body.text, body.source, body.source_type, body.valid_from)
    return {"extractor": r["extractor"], "results": [_out(f, d) for f, d in r["results"]]}


@app.post("/ingest/fact")
def ingest_fact(body: FactIn):
    _validate_iso(body.valid_from, "valid_from")
    f, d = store.ingest(body.entity, body.attribute, body.value, context=body.context,
                        source=body.source, source_type=body.source_type,
                        confidence=body.confidence, valid_from=body.valid_from,
                        depends_on=body.depends_on)
    return _out(f, d)


@app.get("/current")
def current(entity: Optional[str] = None, attribute: Optional[str] = None,
            context: Optional[str] = None):
    return [asdict(f) for f in store.current(entity, attribute, context)]


@app.get("/history")
def history(entity: str, attribute: str, include_rejected: bool = False):
    return [asdict(f) for f in store.history(entity, attribute, include_rejected=include_rejected)]


@app.get("/as_of")
def as_of(entity: str, attribute: str, valid_at: str, known_at: Optional[str] = None,
          context: Optional[str] = None):
    _validate_iso(valid_at, "valid_at")
    _validate_iso(known_at, "known_at")
    return [asdict(f) for f in store.as_of(entity, attribute, valid_at, known_at, context)]


@app.get("/context_pack")
def context_pack(entity: str, context: str = "global"):
    return store.context_pack(entity, context)


@app.get("/conflicts")
def conflicts():
    return [asdict(f) for f in store.conflicts()]


@app.get("/events")
def events():
    return store.events()


@app.get("/explain/{fact_id}")
def explain(fact_id: int):
    try:
        ex = store.explain(fact_id)
    except KeyError:
        raise HTTPException(404, "No such fact")
    return {"fact": asdict(ex["fact"]), "events": ex["events"]}


@app.post("/resolve/{fact_id}")
def resolve(fact_id: int, keep: bool):
    try:
        return asdict(store.resolve(fact_id, keep))
    except KeyError:
        raise HTTPException(404, "No such fact")
