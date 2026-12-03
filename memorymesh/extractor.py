"""Turns free text into structured facts using an LLM (Gemini), with an offline fallback.

The LLM only EXTRACTS claims. The decision (replace / reject / dispute ...) is made by the
deterministic conflict engine, so every outcome stays explainable and testable.
"""
from __future__ import annotations

import json
import re
import time
from datetime import date

import requests

from . import config

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
SOURCE_TYPES = ["system_of_record", "official_config", "documentation", "engineer",
                "manager", "email", "chat", "rumor", "unknown"]

PROMPT = """You extract factual claims from text for a long-term memory system.
Today's date is {today}. Return ONLY a JSON array (no prose, no markdown). Each item:
{{"entity": str, "attribute": str, "value": str, "context": str,
  "confidence": number 0-1, "valid_from": "YYYY-MM-DD" or null}}
Rules:
- entity: the thing the claim is about, as written (e.g. "Server A").
- attribute: a short canonical noun phrase, lowercase (e.g. "python version", "primary region").
  Reuse the same wording for the same kind of property.
- value: the new value only (e.g. "3.12"), not a sentence.
- context: "global" unless the text says an environment such as staging or production.
- valid_from: the date the claim became true, resolving relative dates ("last week") against
  today's date. null if not stated.
- confidence: lower (0.4-0.6) for hedged wording ("I think", "apparently"), higher (0.9) for firm statements.
- If the text contains no factual claim, return [].
Text: \"\"\"{text}\"\"\""""


class ExtractionError(RuntimeError):
    pass


def _parse(raw: str) -> list:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    data = json.loads(raw)
    if isinstance(data, dict):
        data = data.get("facts", [data])
    out = []
    for it in data:
        if not isinstance(it, dict) or not all(it.get(k) for k in ("entity", "attribute", "value")):
            continue
        try:
            conf = max(0.0, min(1.0, float(it.get("confidence", 0.8))))
        except (TypeError, ValueError):
            conf = 0.8
        vf = it.get("valid_from")
        if vf and not re.match(r"^\d{4}-\d{2}-\d{2}", str(vf)):
            vf = None
        out.append({"entity": str(it["entity"]), "attribute": str(it["attribute"]),
                    "value": str(it["value"]), "context": str(it.get("context") or "global"),
                    "confidence": conf, "valid_from": vf})
    return out


def gemini_extract(text: str, today: str | None = None, timeout: int = 40) -> list:
    key = config.api_key()
    if not key:
        raise ExtractionError("No GEMINI_API_KEY set.")
    body = {"contents": [{"parts": [{"text": PROMPT.format(today=today or date.today().isoformat(),
                                                           text=text)}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}
    last = "no model tried"
    for model in config.model_chain():
        for attempt in range(3):           # busy servers (503/429) usually clear in seconds
            try:
                r = requests.post(API.format(model=model), json=body, timeout=timeout,
                                  headers={"x-goog-api-key": key, "Content-Type": "application/json"})
            except requests.RequestException as e:
                last = f"{model}: network error {e}"
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                continue
            if r.status_code == 404:        # model not available to this key: try the next one
                last = f"{model}: HTTP 404"
                break
            if r.status_code in (429, 500, 502, 503, 504):
                last = f"{model}: HTTP {r.status_code}"
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                continue
            if r.status_code != 200:
                raise ExtractionError(f"{model}: HTTP {r.status_code} {r.text[:200]}")
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                return _parse("".join(p.get("text", "") for p in parts))
            except (KeyError, IndexError, ValueError) as e:
                last = f"{model}: unparseable response ({e})"
                break
    raise ExtractionError(f"All models failed. Last: {last}")


_PAT = re.compile(
    r"^(?P<h>(?:i think|i believe|i heard|apparently|maybe|probably)\s+)?(?P<e>.+?)\s+(?:is\s+)?"
    r"(?:still\s+|now\s+)?(?:on|uses|runs|migrated to|moved to|upgraded to)\s+"
    r"python\s+(?P<v>[\w.\-]+)\.?$", re.I)


def rule_extract(text: str, today: str | None = None) -> list:
    """Small offline fallback (python-version sentences only) so the app never fully dies."""
    out = []
    for sent in re.split(r"(?:\.\s+|[\n;])+", text.strip()):
        m = _PAT.match(sent.strip())
        if m:
            out.append({"entity": m["e"], "attribute": "python version",
                        "value": m["v"].rstrip("."), "context": "global",
                        "confidence": 0.5 if m["h"] else 0.8, "valid_from": None})
    return out


def extract(text: str, today: str | None = None) -> tuple:
    """Returns (facts, engine_used). Falls back to rules if the LLM is unavailable."""
    try:
        return gemini_extract(text, today), "gemini"
    except ExtractionError as e:
        return rule_extract(text, today), f"rules (LLM unavailable: {e})"


def ingest_text(store, text: str, source: str = "user input", source_type: str = "unknown",
                valid_from: str | None = None, recorded_at: str | None = None,
                extractor=extract) -> dict:
    """Full pipeline: text -> facts -> conflict engine -> memory."""
    facts, engine_used = extractor(text)
    results = []
    for f in facts:
        fact, d = store.ingest(f["entity"], f["attribute"], f["value"], context=f["context"],
                               source=source, source_type=source_type,
                               confidence=f["confidence"],
                               valid_from=valid_from or f.get("valid_from"),
                               recorded_at=recorded_at)
        results.append((fact, d))
    return {"extractor": engine_used, "results": results}
