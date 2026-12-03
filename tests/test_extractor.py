import json
import pytest
from memorymesh import MemoryStore, extractor, config


class FakeResp:
    def __init__(self, status, payload=None):
        self.status_code, self._p, self.text = status, payload, str(payload)

    def json(self):
        return self._p


def gem(text):
    return FakeResp(200, {"candidates": [{"content": {"parts": [{"text": text}]}}]})


@pytest.fixture(autouse=True)
def env(monkeypatch):
    monkeypatch.setattr(extractor.time, "sleep", lambda *_: None)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "model-a")
    monkeypatch.setenv("GEMINI_FALLBACK_MODELS", "model-b")


def test_parse_plain_and_fenced_json():
    raw = '[{"entity":"Server A","attribute":"python version","value":"3.12","confidence":0.9,"valid_from":"2026-03-01"}]'
    assert extractor._parse(raw)[0]["value"] == "3.12"
    assert extractor._parse("```json\n" + raw + "\n```")[0]["entity"] == "Server A"


def test_parse_drops_bad_items_and_clamps():
    raw = json.dumps([{"entity": "x"}, {"entity": "A", "attribute": "b", "value": "c",
                                         "confidence": 7, "valid_from": "last week"}])
    out = extractor._parse(raw)
    assert len(out) == 1 and out[0]["confidence"] == 1.0 and out[0]["valid_from"] is None


def test_model_fallback_on_404(monkeypatch):
    calls = []

    def fake_post(url, **kw):
        calls.append(url)
        return FakeResp(404, {}) if "model-a" in url else gem('[]')
    monkeypatch.setattr(extractor.requests, "post", fake_post)
    assert extractor.gemini_extract("hi") == []
    assert len(calls) == 2 and "model-b" in calls[1]


def test_all_models_fail_raises(monkeypatch):
    monkeypatch.setattr(extractor.requests, "post", lambda *a, **k: FakeResp(429, {}))
    with pytest.raises(extractor.ExtractionError):
        extractor.gemini_extract("hi")


def test_no_key_falls_back_to_rules(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(config, "load_env", lambda *a, **k: None)
    facts, used = extractor.extract("Server A migrated to Python 3.12.")
    assert used.startswith("rules") and facts[0]["value"] == "3.12"


def test_end_to_end_text_to_conflict_decision(monkeypatch):
    replies = iter([
        gem('[{"entity":"Server A","attribute":"python version","value":"3.10","confidence":0.9,"valid_from":"2025-01-10"}]'),
        gem('[{"entity":"srv-a","attribute":"python version","value":"3.12","confidence":0.9,"valid_from":"2026-03-01"}]'),
    ])
    monkeypatch.setattr(extractor.requests, "post", lambda *a, **k: next(replies))
    m = MemoryStore()
    r1 = extractor.ingest_text(m, "Server A uses Python 3.10", source="config.yaml", source_type="official_config")
    r2 = extractor.ingest_text(m, "srv-a migrated to 3.12", source="ticket", source_type="engineer")
    assert r1["results"][0][1].action == "add"
    assert r2["results"][0][1].action == "replace"
    assert [f.value for f in m.current("Server A", "python version")] == ["3.12"]


def test_retries_busy_server_then_succeeds(monkeypatch):
    seq = iter([FakeResp(503, {}), FakeResp(503, {}), gem('[{"entity":"A","attribute":"b","value":"c"}]')])
    calls = []
    monkeypatch.setattr(extractor.requests, "post", lambda *a, **k: (calls.append(1), next(seq))[1])
    out = extractor.gemini_extract("hi")
    assert out[0]["value"] == "c" and len(calls) == 3


def test_rule_fallback_handles_hedged_sentence():
    f = extractor.rule_extract("I think Server A is still on Python 3.8.")
    assert f[0]["entity"] == "Server A" and f[0]["value"] == "3.8" and f[0]["confidence"] == 0.5
    assert extractor.rule_extract("Server A runs Python 3.14.")[0]["value"] == "3.14"


def test_rule_fallback_ignores_non_python_sentences():
    assert extractor.rule_extract("App X uses Redis.") == []
    assert extractor.rule_extract("DB main is on us-east.") == []


def test_explicit_valid_from_overrides_gemini(monkeypatch):
    monkeypatch.setattr(extractor.requests, "post", lambda *a, **k: gem(
        '[{"entity":"Server A","attribute":"python version","value":"3.12","valid_from":"2025-05-05"}]'))
    m = MemoryStore()
    r = extractor.ingest_text(m, "Server A migrated to 3.12", valid_from="2026-01-15")
    assert r["results"][0][0].valid_from == "2026-01-15"


def test_no_sleep_after_final_attempt(monkeypatch):
    sleeps = []
    monkeypatch.setattr(extractor.time, "sleep", lambda s: sleeps.append(s))
    monkeypatch.setenv("GEMINI_FALLBACK_MODELS", "")
    monkeypatch.setattr(extractor.requests, "post", lambda *a, **k: FakeResp(503, {}))
    with pytest.raises(extractor.ExtractionError):
        extractor.gemini_extract("hi")
    assert len(sleeps) == 2


def test_default_model_chain_and_override(monkeypatch):
    monkeypatch.setenv("MEMORYMESH_NO_DOTENV", "1")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("GEMINI_FALLBACK_MODELS", raising=False)
    assert config.model_chain() == ["gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.8-flash"]
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.7-flash")
    assert config.model_chain()[0] == "gemini-3.7-flash"
