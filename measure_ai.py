"""Measure Gemini token usage and latency for the 3 sample inputs on the AI-details slides.

Run from the project folder:   python measure_ai.py
Makes 9 small Gemini calls (3 inputs x 3 runs). Never prints your key. Changes nothing in the project
except writing submission/ai_measurements.json.
"""
import json
import statistics as st
import time
from datetime import date
from pathlib import Path

import requests

from memorymesh import MemoryStore, config, extractor

INPUTS = [
    ("1  Firm update", "We migrated Server A to Python 3.12 last week."),
    ("2  Hedged claim", "I think Server A is still on Python 3.8."),
    ("3  Two facts, two contexts",
     "Staging runs Python 3.11 while production runs 3.12.4, and the DB primary region moved to eu-west on 2026-11-30."),
]
RUNS = 3

API = getattr(extractor, "API", "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent")
PROMPT = extractor.PROMPT


def call_gemini(key, text):
    """One extraction call. Returns (facts, usage dict, seconds, model). Tries the model chain like the app does."""
    body = {"contents": [{"parts": [{"text": PROMPT.format(today=date.today().isoformat(), text=text)}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    last = "no model tried"
    for model in config.model_chain():
        t0 = time.perf_counter()
        try:
            r = requests.post(API.format(model=model), json=body, timeout=60,
                              headers={"x-goog-api-key": key, "Content-Type": "application/json"})
        except requests.RequestException as e:
            last = f"{model}: network error"
            continue
        secs = time.perf_counter() - t0
        if r.status_code in (404, 429) or r.status_code >= 500:
            last = f"{model}: HTTP {r.status_code}"
            continue
        if r.status_code != 200:
            raise SystemExit(f"{model}: HTTP {r.status_code}. Check your key and model name.")
        data = r.json()
        parts = data["candidates"][0]["content"]["parts"]
        facts = extractor._parse("".join(p.get("text", "") for p in parts))
        u = data.get("usageMetadata", {})
        usage = {"prompt": u.get("promptTokenCount"), "output": u.get("candidatesTokenCount"),
                 "total": u.get("totalTokenCount")}
        return facts, usage, secs, model
    return None, None, None, last


def ingest_ms(facts):
    """Time the engine + SQLite for these facts on a fresh in-memory store."""
    store = MemoryStore(":memory:")
    t0 = time.perf_counter()
    for f in facts:
        store.ingest(f["entity"], f["attribute"], f["value"], context=f["context"], source="measure_ai",
                     source_type="engineer", confidence=f["confidence"], valid_from=f.get("valid_from"))
    return (time.perf_counter() - t0) * 1000


def main():
    key = config.api_key()
    if not key:
        raise SystemExit("No Gemini key found. Put GEMINI_API_KEY=... in your .env file first.")
    rows, models = [], set()
    for name, text in INPUTS:
        runs = []
        for _ in range(RUNS):
            t0 = time.perf_counter()
            facts, usage, gem_s, model = call_gemini(key, text)
            if facts is None:
                print(f"  skipped one run of '{name}' ({model}). Gemini may be busy; run the script again.")
                continue
            eng_ms = ingest_ms(facts)
            e2e = time.perf_counter() - t0
            models.add(model)
            runs.append((usage, gem_s, eng_ms, e2e, len(facts)))
        if not runs:
            continue
        med = lambda xs: st.median(xs)
        rows.append({
            "scenario": name, "input": text, "runs": len(runs), "facts_extracted": runs[-1][4],
            "prompt_tokens": int(med([r[0]["prompt"] for r in runs])),
            "output_tokens": int(med([r[0]["output"] for r in runs])),
            "total_tokens": int(med([r[0]["total"] for r in runs])),
            "end_to_end_s": med([r[3] for r in runs]),
            "gemini_s": med([r[1] for r in runs]),
            "engine_ms": med([r[2] for r in runs]),
        })
    if not rows:
        raise SystemExit("No successful runs. Try again in a minute.")

    # engine-only speed: 200 ingests of the same fact pattern on an in-memory store
    store = MemoryStore(":memory:")
    t0 = time.perf_counter()
    for i in range(200):
        store.ingest(f"Server {i % 20}", "python version", f"3.{10 + i % 5}", source_type="engineer",
                     valid_from="2026-03-01", recorded_at=f"2026-03-01T09:{i // 60:02d}:{i % 60:02d}")
    eng_rate = 200 / (time.perf_counter() - t0)

    print("\nModel used:", ", ".join(sorted(models)))
    print(f"(median of up to {RUNS} runs per input)\n")
    print(f"{'Scenario':<30}{'Prompt':>8}{'Output':>8}{'Total':>8}{'End-to-end s':>14}{'Gemini s':>10}{'Engine+DB ms':>14}")
    for r in rows:
        print(f"{r['scenario']:<30}{r['prompt_tokens']:>8}{r['output_tokens']:>8}{r['total_tokens']:>8}"
              f"{r['end_to_end_s']:>14.2f}{r['gemini_s']:>10.2f}{r['engine_ms']:>14.1f}")
    print(f"\nEngine only (no Gemini): about {eng_rate:,.0f} decisions per second on this machine.")

    out = Path("submission")
    out.mkdir(exist_ok=True)
    (out / "ai_measurements.json").write_text(json.dumps(
        {"models": sorted(models), "runs_per_input": RUNS, "engine_decisions_per_s": round(eng_rate), "rows": rows},
        indent=2))
    print("\nSaved submission/ai_measurements.json. Type these numbers into slide 17 of the deck.")


if __name__ == "__main__":
    main()
