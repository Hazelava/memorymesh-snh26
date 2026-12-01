# MemoryMesh benchmark

50 generated conflict cases, 85 questions. Accuracy = share of questions answered exactly right.

| Scenario | What it tests | MemoryMesh | Append-all | Last-write-wins |
|---|---|---|---|---|
| update | Newer fact replaces stale one | 100% | 0% | 100% |
| noise | Weak source must not overwrite strong | 100% | 0% | 0% |
| history | Valid-time history queries | 100% | 0% | 33% |
| bitemporal | 'What did we believe on date X' | 100% | 33% | 67% |
| context | Same attribute, different contexts | 100% | 0% | 50% |
| dispute | Detect unresolvable disagreement | 100% | 0% | 0% |
| dependency | Flag facts that relied on changed fact | 100% | 0% | 0% |
| late_arrival | Old info arriving late | 100% | 0% | 50% |
| duplicates | Repeated confirmations | 100% | 50% | 50% |
| refinement | More specific fact beats vaguer restatement | 100% | 0% | 0% |
| **Overall** | | **100%** | **12%** | **41%** |

Baselines get entity resolution and 'known on' filtering for free; they lack temporal validity, source trust, context, dependency tracking and dispute detection. Cases are deterministic (see `benchmark.py`).
