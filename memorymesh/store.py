"""SQLite-backed bitemporal memory store. Nothing is ever deleted: history is the audit trail."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from .engine import EngineConfig, decide
from .entity import normalize_attribute, normalize_entity
from .models import ACTIVE, Decision, Fact
from .trust import trust_for

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  entity TEXT, display_entity TEXT, attribute TEXT, value TEXT, context TEXT,
  source TEXT, source_type TEXT, trust REAL, confidence REAL,
  valid_from TEXT, valid_to TEXT, recorded_at TEXT, superseded_at TEXT,
  status TEXT, supersedes INTEGER, depends_on TEXT, corroborated_by TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  recorded_at TEXT, action TEXT, reason TEXT, entity TEXT, attribute TEXT,
  value TEXT, source TEXT, fact_id INTEGER, affected_ids TEXT);
"""


def _dt(s: str, end_of_day: bool = False) -> datetime:
    if len(s) == 10:
        s += "T23:59:59" if end_of_day else "T00:00:00"
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    # Normalise everything to naive UTC so aware and naive timestamps can be compared.
    return d.astimezone(timezone.utc).replace(tzinfo=None) if d.tzinfo else d


class MemoryStore:
    def __init__(self, path: str = ":memory:", config: EngineConfig | None = None):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        self.cfg = config or EngineConfig()

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _to_fact(r: sqlite3.Row) -> Fact:
        d = dict(r)
        d["depends_on"] = json.loads(d["depends_on"] or "[]")
        d["corroborated_by"] = json.loads(d["corroborated_by"] or "[]")
        return Fact(**d)

    def _insert(self, f: Fact) -> int:
        cur = self.db.execute(
            """INSERT INTO facts(entity,display_entity,attribute,value,context,source,source_type,
               trust,confidence,valid_from,valid_to,recorded_at,superseded_at,status,supersedes,
               depends_on,corroborated_by,reason) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (f.entity, f.display_entity, f.attribute, f.value, f.context, f.source, f.source_type,
             f.trust, f.confidence, f.valid_from, f.valid_to, f.recorded_at, f.superseded_at,
             f.status, f.supersedes, json.dumps(f.depends_on), json.dumps(f.corroborated_by),
             f.reason))
        self.db.commit()
        f.id = cur.lastrowid
        return f.id

    def _update(self, f: Fact) -> None:
        self.db.execute(
            """UPDATE facts SET status=?, valid_to=?, superseded_at=?, confidence=?,
               corroborated_by=?, reason=? WHERE id=?""",
            (f.status, f.valid_to, f.superseded_at, f.confidence,
             json.dumps(f.corroborated_by), f.reason, f.id))
        self.db.commit()

    def get(self, fact_id: int) -> Fact:
        r = self.db.execute("SELECT * FROM facts WHERE id=?", (fact_id,)).fetchone()
        if r is None:
            raise KeyError(fact_id)
        return self._to_fact(r)

    def _slot(self, entity: str, attribute: str) -> list:
        rows = self.db.execute(
            "SELECT * FROM facts WHERE entity=? AND attribute=? AND status!='rejected'",
            (entity, attribute)).fetchall()
        return [self._to_fact(r) for r in rows]

    def _log(self, rec: str, d: Decision, new: Fact) -> None:
        self.db.execute(
            """INSERT INTO events(recorded_at,action,reason,entity,attribute,value,source,
               fact_id,affected_ids) VALUES(?,?,?,?,?,?,?,?,?)""",
            (rec, d.action, d.reason, new.entity, new.attribute, new.value, new.source,
             new.id, json.dumps(d.affected_ids)))
        self.db.commit()

    # ------------------------------------------------------------------- ingest
    def ingest(self, entity: str, attribute: str, value: str, *, context: str = "global",
               source: str = "unknown", source_type: str = "unknown", confidence: float = 0.8,
               valid_from: str | None = None, recorded_at: str | None = None,
               depends_on: list | None = None, trust: float | None = None):
        """Add one claim. Returns (fact, decision). `recorded_at` can be set to simulate time."""
        rec = recorded_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        new = Fact(
            entity=normalize_entity(entity), display_entity=entity.strip(),
            attribute=normalize_attribute(attribute), value=str(value).strip(),
            context=(context or "global").strip().lower(), source=source,
            source_type=source_type, trust=trust if trust is not None else trust_for(source_type),
            confidence=confidence, valid_from=(valid_from or rec)[:10], recorded_at=rec,
            depends_on=list(depends_on or []))
        d = decide(new, self._slot(new.entity, new.attribute), self.cfg)
        new.reason = d.reason
        stored = self._apply(new, d, rec)
        self._log(rec, d, stored)
        return stored, d

    def _apply(self, new: Fact, d: Decision, rec: str) -> Fact:
        a = d.action
        if a in ("add", "coexist"):
            self._insert(new)
        elif a == "confirm":
            f = self.get(d.affected_ids[0])
            if d.scores.get("independent", True):
                f.corroborated_by.append(new.source)
                f.confidence = round(min(0.99, 1 - (1 - f.confidence) * (1 - new.confidence * new.trust)), 3)
                f.reason = f"Independently corroborated by {new.source}."
                self._update(f)
            return f
        elif a in ("replace", "modify"):
            for fid in d.affected_ids:
                f = self.get(fid)
                f.status, f.valid_to, f.superseded_at = "historical", new.valid_from, rec
                self._update(f)
            new.supersedes = d.affected_ids[0]
            self._insert(new)
            d.flagged_ids = self._flag_dependents(d.affected_ids, new)
        elif a == "reject":
            new.status = "rejected"
            self._insert(new)
        elif a == "dispute":
            new.status = "disputed"
            new.valid_to = d.scores.get("valid_to")
            for fid in d.affected_ids:
                f = self.get(fid)
                f.status = "disputed"
                f.reason = f"Disputed: '{new.value}' from {new.source} conflicts with this."
                self._update(f)
            self._insert(new)
        elif a == "backfill":
            new.status, new.valid_to = "historical", d.scores["valid_to"]
            self._insert(new)
        return new

    def _flag_dependents(self, closed_ids: list, cause: Fact) -> list:
        flagged = []
        rows = self.db.execute("SELECT * FROM facts WHERE status='current'").fetchall()
        for r in rows:
            f = self._to_fact(r)
            hit = set(f.depends_on) & set(closed_ids)
            if hit:
                f.status = "needs_review"
                f.reason = (f"Depends on fact #{sorted(hit)[0]}, which was superseded by "
                            f"#{cause.id} ({cause.value}). Verify this is still true.")
                self._update(f)
                flagged.append(f.id)
        return flagged

    # ------------------------------------------------------------ human review
    def all_facts(self, include_rejected: bool = True) -> list:
        sts = None if include_rejected else ("current", "historical", "disputed", "needs_review")
        return self._filter(statuses=sts)

    def reset(self) -> None:
        self.db.execute("DELETE FROM facts")
        self.db.execute("DELETE FROM events")
        self.db.execute("DELETE FROM sqlite_sequence WHERE name IN ('facts','events')")
        self.db.commit()

    def resolve(self, fact_id: int, keep: bool) -> Fact:
        """A human settles a disputed / needs_review fact: keep it or reject it."""
        rec = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        f = self.get(fact_id)
        sibs = [s for s in self._slot(f.entity, f.attribute)
                if s.id != f.id and s.context == f.context and s.status == "disputed"]
        if keep:
            f.status = "current" if f.valid_to is None else "historical"
            f.reason = "Confirmed by a human reviewer."
            for s in sibs:
                s.status, s.reason = "rejected", f"Rejected by a human reviewer in favour of #{f.id}."
                self._update(s)
            affected = [f.id] + [s.id for s in sibs]
            verb = "Kept"
        else:
            f.status, f.reason = "rejected", "Rejected by a human reviewer."
            affected = [f.id]
            if len(sibs) == 1:  # the other side of the dispute is no longer contested
                s = sibs[0]
                s.status = "current" if s.valid_to is None else "historical"
                s.reason = "Dispute resolved: the competing claim was rejected."
                self._update(s)
                affected.append(s.id)
            verb = "Rejected"
        self._update(f)
        self._log(rec, Decision("resolve", f"{verb} '{f.value}' for {f.display_entity} / "
                                f"{f.attribute} after human review.", affected), f)
        return f

    # ------------------------------------------------------------------ queries
    def _filter(self, entity=None, attribute=None, context=None, statuses=None) -> list:
        q, args = "SELECT * FROM facts WHERE 1=1", []
        if entity:
            q += " AND entity=?"; args.append(normalize_entity(entity))
        if attribute:
            q += " AND attribute=?"; args.append(normalize_attribute(attribute))
        if context:
            q += " AND context=?"; args.append(context.lower())
        if statuses:
            q += f" AND status IN ({','.join('?' * len(statuses))})"; args += list(statuses)
        q += " ORDER BY valid_from, id"
        return [self._to_fact(r) for r in self.db.execute(q, args).fetchall()]

    def current(self, entity=None, attribute=None, context=None) -> list:
        """What we believe is true right now (open-ended, not rejected, not superseded)."""
        return [f for f in self._filter(entity, attribute, context, ACTIVE) if f.valid_to is None]

    def context_pack(self, entity: str, context: str = "global") -> dict:
        """Facts currently believed about `entity` for `context`, inheriting from 'global'."""
        ctx = (context or "global").strip().lower()
        active = self.current(entity)
        ctx_attrs = {f.attribute for f in active if f.context == ctx}
        selected = [(f, False) for f in active if f.context == ctx]
        if ctx != "global":
            selected += [(f, True) for f in active
                         if f.context == "global" and f.attribute not in ctx_attrs]
        selected.sort(key=lambda pair: (pair[0].attribute, pair[0].id or 0))
        facts = [{
            "id": f.id, "attribute": f.attribute, "value": f.value, "context": f.context,
            "source": f.source, "source_type": f.source_type, "confidence": f.confidence,
            "valid_from": f.valid_from, "status": f.status, "inherited": inherited,
        } for f, inherited in selected]
        warnings = [
            f"#{f.id} {f.attribute} = {f.value} is {f.status}: {f.reason}"
            if f.reason else f"#{f.id} {f.attribute} = {f.value} is {f.status}."
            for f, _ in selected if f.status in ("disputed", "needs_review")
        ]
        return {"entity": normalize_entity(entity), "context": ctx,
                "facts": facts, "warnings": warnings}

    def history(self, entity: str, attribute: str, context=None, include_rejected=False) -> list:
        sts = None if include_rejected else ("current", "historical", "disputed", "needs_review")
        return self._filter(entity, attribute, context, sts)

    def as_of(self, entity: str, attribute: str, valid_at: str, known_at: str | None = None,
              context: str | None = None) -> list:
        """Bitemporal query: what was true on `valid_at`, as believed on `known_at`."""
        out = []
        va = _dt(valid_at).date()
        ka = _dt(known_at, end_of_day=True) if known_at else None
        for f in self._filter(entity, attribute, context):
            if f.status == "rejected":
                continue
            if ka and _dt(f.recorded_at) > ka:
                continue
            vt = f.valid_to
            if ka and f.superseded_at and ka < _dt(f.superseded_at):
                vt = None  # at that time we did not yet know the fact had ended
            if f.valid_from and _dt(f.valid_from).date() <= va and (vt is None or va < _dt(vt).date()):
                out.append(f)
        return sorted(out, key=lambda f: -f.confidence)

    def conflicts(self) -> list:
        return self._filter(statuses=("disputed", "needs_review"))

    def events(self) -> list:
        return [dict(r) for r in self.db.execute("SELECT * FROM events ORDER BY id").fetchall()]

    def explain(self, fact_id: int) -> dict:
        f = self.get(fact_id)
        evs = [e for e in self.events()
               if e["fact_id"] == fact_id or fact_id in json.loads(e["affected_ids"])]
        return {"fact": f, "events": evs}
