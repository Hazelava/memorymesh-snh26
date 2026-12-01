"""Benchmark: MemoryMesh vs two naive memories on 50 generated conflict cases.

Run:  python benchmark.py        (writes BENCHMARK.md and benchmark_results.json)

Baselines (deliberately given every advantage that does not need new logic):
  * Append-all       : stores every claim, returns every value it has seen.
  * Last-write-wins  : returns the most recently *recorded* value.
Both get the same entity resolution as MemoryMesh ("srv-a" == "Server A") and can filter by
"known on" date. What they lack is temporal validity, source trust, context, dependency
tracking and dispute detection: exactly the things MemoryMesh adds.
Cases are generated deterministically, so results are reproducible.
"""
from __future__ import annotations

import json
from datetime import date, timedelta

from memorymesh import MemoryStore
from memorymesh.entity import normalize_attribute, normalize_entity

BASE = date(2025, 1, 1)


def d(n: int) -> str:
    return (BASE + timedelta(days=n)).isoformat()


ENTS = [("Server A", "srv-a", "the A server"), ("Server B", "srv-b", "the B server"),
        ("Server C", "srv-c", "the C server"), ("DB Main", "db-main", "main db"),
        ("API Gateway", "api-gateway", "gateway api"), ("Cache Node", "cache-node", "node cache")]
ATTRS = [("python version", ["3.8", "3.9", "3.10", "3.11", "3.12", "3.13"]),
         ("primary region", ["us-east", "eu-west", "ap-south", "us-west", "eu-north", "sa-east"]),
         ("owner", ["Asha", "Ravi", "Meera", "Kiran", "Divya", "Imran"]),
         ("max connections", ["100", "200", "300", "500", "800", "1000"]),
         ("tls version", ["1.0", "1.1", "1.2", "1.3", "1.4", "1.5"])]


def pick(i: int):
    ent = ENTS[i % len(ENTS)]
    attr, vals = ATTRS[i % len(ATTRS)]
    return ent, attr, [vals[(i + j) % len(vals)] for j in range(6)]


def claim(ent, attr, value, st, vf, rec=None, ctx="global", conf=0.9, key=None, deps=None, alias=0):
    return {"entity": ent[alias % 3], "attribute": attr, "value": value, "source_type": st,
            "valid_from": d(vf), "recorded_at": (d(rec) if rec is not None else d(vf)) + "T09:00:00",
            "context": ctx, "confidence": conf, "key": key, "depends_on": deps or []}


def cur(ent, attr, expected, ctx="global"):
    return {"kind": "current", "entity": ent[0], "attribute": attr, "context": ctx,
            "expected": set(expected)}


# ------------------------------------------------------------------ case builders
def c_update(i):
    ent, a, v = pick(i)
    return [claim(ent, a, v[0], "official_config", 0),
            claim(ent, a, v[1], "engineer", 300, alias=1)], [cur(ent, a, [v[1]])]


def c_noise(i):
    ent, a, v = pick(i)
    st = "rumor" if i % 2 == 0 else "chat"
    return [claim(ent, a, v[0], "official_config", 0),
            claim(ent, a, v[1], st, 5, conf=0.7, alias=2)], [cur(ent, a, [v[0]])]


def c_history(i):
    ent, a, v = pick(i)
    asq = lambda day, exp: {"kind": "as_of", "entity": ent[0], "attribute": a, "valid_at": d(day),
                            "known_at": None, "context": "global", "expected": {exp}}
    return ([claim(ent, a, v[0], "documentation", 0), claim(ent, a, v[1], "engineer", 100, alias=1),
             claim(ent, a, v[2], "engineer", 200, alias=2)],
            [asq(50, v[0]), asq(150, v[1]), cur(ent, a, [v[2]])])


def c_bitemporal(i):
    ent, a, v = pick(i)
    q = lambda va, ka, exp: {"kind": "as_of", "entity": ent[0], "attribute": a, "valid_at": d(va),
                             "known_at": ka and d(ka), "context": "global", "expected": {exp}}
    return ([claim(ent, a, v[0], "official_config", 0),
             claim(ent, a, v[1], "engineer", 60, rec=62, alias=1)],
            [q(61, 61, v[0]), q(61, None, v[1]), q(30, None, v[0])])


def c_context(i):
    ent, a, v = pick(i)
    return ([claim(ent, a, v[0], "engineer", 0, ctx="production"),
             claim(ent, a, v[1], "engineer", 10, ctx="staging", alias=1)],
            [cur(ent, a, [v[0]], "production"), cur(ent, a, [v[1]], "staging")])


def c_dispute(i):
    ent, a, v = pick(i)
    return ([claim(ent, a, v[0], "engineer", 0), claim(ent, a, v[1], "engineer", 0, rec=0, alias=1)],
            [{"kind": "flag", "what": "disputed", "entity": ent[0], "attribute": a, "expected": True}])


def c_dependency(i):
    ent, a, v = pick(i)
    return ([claim(ent, a, v[0], "official_config", 0, key="p"),
             claim(ENTS[(i + 1) % 6], "build target", "wheels-" + v[0], "documentation", 10,
                   key="c", deps=["p"]),
             claim(ent, a, v[1], "engineer", 400, alias=1)],
            [{"kind": "flag", "what": "needs_review", "key": "c", "expected": True}])


def c_late(i):
    ent, a, v = pick(i)
    asq = {"kind": "as_of", "entity": ent[0], "attribute": a, "valid_at": d(50), "known_at": None,
           "context": "global", "expected": {v[0]}}
    return ([claim(ent, a, v[1], "engineer", 100),
             claim(ent, a, v[0], "documentation", 10, rec=150, alias=1)],
            [cur(ent, a, [v[1]]), asq])


def c_duplicates(i):
    ent, a, v = pick(i)
    return ([claim(ent, a, v[0], st, n * 5, alias=n) for n, st in
             enumerate(["official_config", "documentation", "engineer", "email"])],
            [cur(ent, a, [v[0]]),
             {"kind": "entries", "entity": ent[0], "attribute": a, "expected": 1}])


def c_refine(i):
    ent = ENTS[i % 6]
    base = ["3.9", "3.10", "3.11", "3.12", "3.13"][i % 5]
    return ([claim(ent, "python version", base, "engineer", 0),
             claim(ent, "python version", base + ".4", "system_of_record", 30, alias=1),
             claim(ent, "python version", base, "documentation", 60, alias=2)],
            [cur(ent, "python version", [base + ".4"])])


CATEGORIES = [
    ("update", "Newer fact replaces stale one", c_update),
    ("noise", "Weak source must not overwrite strong", c_noise),
    ("history", "Valid-time history queries", c_history),
    ("bitemporal", "'What did we believe on date X'", c_bitemporal),
    ("context", "Same attribute, different contexts", c_context),
    ("dispute", "Detect unresolvable disagreement", c_dispute),
    ("dependency", "Flag facts that relied on changed fact", c_dependency),
    ("late_arrival", "Old info arriving late", c_late),
    ("duplicates", "Repeated confirmations", c_duplicates),
    ("refinement", "More specific fact beats vaguer restatement", c_refine),
]


# ------------------------------------------------------------------ systems under test
class MemoryMeshSystem:
    name = "MemoryMesh"

    def __init__(self):
        self.s, self.ids = MemoryStore(), {}

    def ingest(self, c):
        f, _ = self.s.ingest(c["entity"], c["attribute"], c["value"], context=c["context"],
                             source=c["source_type"], source_type=c["source_type"],
                             confidence=c["confidence"], valid_from=c["valid_from"],
                             recorded_at=c["recorded_at"],
                             depends_on=[self.ids[k] for k in c["depends_on"]])
        if c["key"]:
            self.ids[c["key"]] = f.id

    def answer(self, q):
        k = q["kind"]
        if k == "current":
            return {f.value for f in self.s.current(q["entity"], q["attribute"], q["context"])}
        if k == "as_of":
            return {f.value for f in self.s.as_of(q["entity"], q["attribute"], q["valid_at"],
                                                  q["known_at"], q["context"])}
        if k == "flag" and q["what"] == "needs_review":
            return self.s.get(self.ids[q["key"]]).status == "needs_review"
        if k == "flag":
            return any(f.status == "disputed" for f in
                       self.s.history(q["entity"], q["attribute"]))
        return len(self.s.history(q["entity"], q["attribute"], include_rejected=True))


class _Naive:
    def __init__(self):
        self.rows = []

    def ingest(self, c):
        self.rows.append((normalize_entity(c["entity"]), normalize_attribute(c["attribute"]),
                          c["value"], c["recorded_at"]))

    def _rows(self, q, known=None):
        e, a = normalize_entity(q["entity"]), normalize_attribute(q["attribute"])
        r = [x for x in self.rows if x[0] == e and x[1] == a]
        return [x for x in r if x[3][:10] <= known] if known else r

    def _values(self, rows):
        raise NotImplementedError

    def answer(self, q):
        k = q["kind"]
        if k == "flag":
            return False  # no concept of disputes or dependencies
        if k == "entries":
            return len(self._rows(q))
        return self._values(self._rows(q, q.get("known_at") if k == "as_of" else None))


class AppendAll(_Naive):
    name = "Append-all"

    def _values(self, rows):
        return {r[2] for r in rows}


class LastWriteWins(_Naive):
    name = "Last-write-wins"

    def _values(self, rows):
        return {max(rows, key=lambda r: r[3])[2]} if rows else set()


SYSTEMS = [MemoryMeshSystem, AppendAll, LastWriteWins]


# ------------------------------------------------------------------ runner
def run(per_category: int = 5) -> dict:
    cats = {c[0]: {"label": c[1], "n_cases": 0, "n_queries": 0,
                   "correct": {s.name: 0 for s in SYSTEMS}} for c in CATEGORIES}
    failures = []
    for name, _, build in CATEGORIES:
        for i in range(per_category):
            claims, queries = build(i)
            cats[name]["n_cases"] += 1
            for S in SYSTEMS:
                sys_ = S()
                for c in claims:
                    sys_.ingest(c)
                for q in queries:
                    ok = sys_.answer(q) == q["expected"]
                    cats[name]["correct"][S.name] += ok
                    if S is MemoryMeshSystem and not ok:
                        failures.append({"category": name, "case": i, "query": q,
                                         "got": sys_.answer(q)})
            cats[name]["n_queries"] += len(queries)
    names = [s.name for s in SYSTEMS]
    total_q = sum(c["n_queries"] for c in cats.values())
    overall = {n: round(sum(c["correct"][n] for c in cats.values()) / total_q, 3) for n in names}
    for c in cats.values():
        c["accuracy"] = {n: round(c["correct"][n] / c["n_queries"], 3) for n in names}
    return {"systems": names, "categories": cats, "overall": overall, "total_queries": total_q,
            "total_cases": sum(c["n_cases"] for c in cats.values()),
            "memory_mesh_failures": failures}


def to_markdown(r: dict) -> str:
    names = r["systems"]
    out = [f"# MemoryMesh benchmark\n",
           f"{r['total_cases']} generated conflict cases, {r['total_queries']} questions. "
           f"Accuracy = share of questions answered exactly right.\n",
           "| Scenario | What it tests | " + " | ".join(names) + " |",
           "|---|---|" + "---|" * len(names)]
    for k, c in r["categories"].items():
        out.append(f"| {k} | {c['label']} | " + " | ".join(f"{c['accuracy'][n]:.0%}" for n in names) + " |")
    out.append("| **Overall** | | " + " | ".join(f"**{r['overall'][n]:.0%}**" for n in names) + " |")
    out.append("\nBaselines get entity resolution and 'known on' filtering for free; they lack "
               "temporal validity, source trust, context, dependency tracking and dispute "
               "detection. Cases are deterministic (see `benchmark.py`).")
    return "\n".join(out)


if __name__ == "__main__":
    res = run()
    md = to_markdown(res)
    print(md)
    open("BENCHMARK.md", "w", encoding="utf-8").write(md + "\n")
    json.dump(res, open("benchmark_results.json", "w", encoding="utf-8"), indent=2, default=list)
    if res["memory_mesh_failures"]:
        print(f"\nMemoryMesh missed {len(res['memory_mesh_failures'])} question(s):")
        for f in res["memory_mesh_failures"][:5]:
            print(" ", f["category"], f["query"].get("kind"), "expected", f["query"]["expected"],
                  "got", f["got"])
