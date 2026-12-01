"""Scripted demo: intentionally conflicting information. Run: python demo.py"""
from memorymesh import MemoryStore, scenario

m = MemoryStore()
print("=== MemoryMesh demo: conflict-aware memory ===")
for title, fact, d in scenario.run(m):
    print(f"\n[{d.action.upper():8}] {title}\n           -> {d.reason}")
    if d.flagged_ids:
        print(f"           -> flagged for review: fact(s) {d.flagged_ids}")

print("\n=== Timeline for Server A / python version ===")
for f in m.history("Server A", "python version"):
    print(f"  {f.valid_from} -> {f.valid_to or 'now':10}  {f.value:7} ctx={f.context:10} "
          f"[{f.status}] conf={f.confidence:.2f} src={f.source}")

print("\n=== Time travel (global context) ===")
q = lambda **k: [f.value for f in m.as_of("Server A", "python version", context="global", **k)]
print("  True in mid-2025?                         ", q(valid_at="2025-06-01"))
print("  True in mid-2026?                         ", q(valid_at="2026-06-01"))
print("  What did we BELIEVE on 2026-02-15 about April 2026?", q(valid_at="2026-04-01", known_at="2026-02-15"))

print("\n=== Needs human attention ===")
for f in m.conflicts():
    print(f"  #{f.id} {f.display_entity}/{f.attribute} = {f.value} [{f.status}] {f.reason}")
