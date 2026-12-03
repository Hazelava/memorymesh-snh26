"""Tiny .env loader (no extra dependency). Secrets live in .env, never in code or git."""
import os
from pathlib import Path


def load_env(path: str = ".env") -> None:
    if os.environ.get("MEMORYMESH_NO_DOTENV"):
        return
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def api_key() -> str | None:
    load_env()
    return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")


def model_chain() -> list:
    """Primary model first, then fallbacks (tried on 404 / 429 / 5xx)."""
    load_env()
    primary = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    extra = os.environ.get("GEMINI_FALLBACK_MODELS",
                           "gemini-3.5-flash-lite,gemini-3.7-flash,gemini-3.8-flash")
    chain = [primary] + [m.strip() for m in extra.split(",") if m.strip()]
    return list(dict.fromkeys(chain))
