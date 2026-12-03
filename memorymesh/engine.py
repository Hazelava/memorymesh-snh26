"""Conflict engine: decides how a new fact relates to what is already remembered.

Pure logic (no database), so it is easy to test and to explain to judges.

Actions
  add       nothing known yet
  confirm   same value again -> corroboration, confidence goes up
  replace   newer / stronger fact supersedes the old one (old becomes historical)
  modify    new fact is a refinement of the old one (3.12 -> 3.12.4)
  coexist   same attribute but a different context (production vs staging)
  (hedged claims at or below the tentative threshold are flagged instead of replacing)
  reject    much weaker source contradicts a stronger one -> kept only in the audit log
  (a moderately weaker but newer claim is flagged as a dispute for human review instead)
  dispute   comparable evidence on both sides -> both flagged, needs a human
  backfill  fact about the past that fills a gap in the timeline
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .models import ACTIVE, Decision, Fact


@dataclass
class EngineConfig:
    margin: float = 0.15           # score gap needed before one source "beats" another
    half_life_days: float = 180.0  # an old claim loses half its weight every N days
    tentative_confidence: float = 0.6  # hedged claims ("I think...") at or below this never overwrite
    untrusted_trust: float = 0.3       # sources at or below this (rumors) can't challenge a trusted fact
    trusted_trust: float = 0.6         # ...held by a source at or above this


def _d(s: str) -> date:
    return date.fromisoformat(s[:10])


def _nv(v: str) -> str:
    return " ".join(str(v).lower().split())


def _is_refinement(new_v: str, old_v: str) -> bool:
    return new_v != old_v and new_v.startswith(old_v + ".")


def decide(new: Fact, slot: list, cfg: EngineConfig | None = None) -> Decision:
    """`slot` = every non-rejected fact stored for the same entity + attribute."""
    cfg = cfg or EngineConfig()
    same = [f for f in slot if f.context == new.context]
    others = [f for f in slot if f.context != new.context
              and f.status in ACTIVE and f.valid_to is None]
    active = [f for f in same if f.status in ACTIVE and f.valid_to is None]
    nv = _nv(new.value)
    new_s = new.trust * new.confidence

    if not active:
        if others:
            ctxs = ", ".join(sorted({f.context for f in others}))
            return Decision(
                "coexist",
                f"'{new.attribute}' of {new.display_entity} already has a value in another "
                f"context ({ctxs}). This one applies to '{new.context}', so both are kept.",
                [f.id for f in others])
        return Decision("add", "No existing memory for this entity and attribute; stored as new.")

    nvf = _d(new.valid_from)
    latest = max(active, key=lambda f: _d(f.valid_from))

    # ---- The new fact describes a period BEFORE the current one began -------------
    if nvf < _d(latest.valid_from):
        covering = next((f for f in same if _d(f.valid_from) <= nvf
                         and (f.valid_to is None or nvf < _d(f.valid_to))), None)
        if covering is None:
            later = [_d(f.valid_from) for f in same if _d(f.valid_from) > nvf]
            vt = min(later).isoformat()
            return Decision("backfill",
                            f"Describes the past ({nvf} to {vt}), a gap in the timeline. "
                            f"Stored as historical; the current value is untouched.",
                            [], {"valid_to": vt})
        if _nv(covering.value) == nv:
            return Decision("confirm", "Matches what is already recorded for that period.",
                            [covering.id])
        old_s = covering.trust * covering.confidence
        sc = {"new_score": round(new_s, 2), "old_score": round(old_s, 2),
              "valid_to": covering.valid_to}
        if new_s + cfg.margin < old_s:
            return Decision("reject",
                            f"Contradicts established history ({covering.value} on {nvf}) and "
                            f"comes from a weaker source ({new_s:.2f} vs {old_s:.2f}).",
                            [covering.id], sc)
        return Decision("dispute",
                        f"Contradicts recorded history ({covering.value}) with comparable "
                        f"evidence ({new_s:.2f} vs {old_s:.2f}); flagged for review.",
                        [covering.id], sc)

    # ---- The new fact is about "now" or later --------------------------------------
    for f in active:
        if _nv(f.value) == nv:
            independent = new.source != f.source and new.source not in f.corroborated_by
            if not independent:
                return Decision("confirm", f"Repeat of the same claim from the same source "
                                f"({new.source}); not independent evidence, so confidence is "
                                f"unchanged.", [f.id], {"independent": False})
            return Decision("confirm", f"Same value as an existing memory; independently "
                            f"corroborated by {new.source}.", [f.id], {"independent": True})
        if _is_refinement(_nv(f.value), nv):
            return Decision("confirm", f"Less specific than the stored '{f.value}', consistent "
                            f"with it.", [f.id])
    for f in active:
        if _is_refinement(nv, _nv(f.value)):
            return Decision("modify", f"'{new.value}' refines '{f.value}' (same fact, more "
                            f"detail). Old version kept as history.", [f.id])

    def old_score(f: Fact) -> float:
        age = max((nvf - _d(f.valid_from)).days, 0)
        return f.trust * f.confidence * (0.5 ** (age / cfg.half_life_days))

    old = max(active, key=old_score)
    old_s = old_score(old)
    age = max((nvf - _d(old.valid_from)).days, 0)
    sc = {"new_score": round(new_s, 2), "old_score": round(old_s, 2), "age_days": age}
    ids = [f.id for f in active]

    gap = old_s - new_s
    if new.trust <= cfg.untrusted_trust and old.trust >= cfg.trusted_trust:
        return Decision("reject",
                        f"Source '{new.source}' is unverified (trust {new.trust:.2f}) and cannot "
                        f"challenge '{old.value}' from '{old.source}' (trust {old.trust:.2f}), "
                        f"however old that fact is. Kept in the audit log only.", ids, sc)
    if gap > 2 * cfg.margin:
        return Decision("reject",
                        f"Source '{new.source}' ({new_s:.2f}) is much weaker than the existing "
                        f"'{old.value}' from '{old.source}' ({old_s:.2f}). Kept in the audit "
                        f"log only.", ids, sc)
    if gap > cfg.margin:
        return Decision("dispute",
                        f"'{new.value}' is newer but from a somewhat weaker source "
                        f"({new_s:.2f} vs {old_s:.2f}). Too plausible to discard, too weak to "
                        f"trust automatically; flagged for human review.", ids, sc)
    if nvf == _d(old.valid_from) and abs(new_s - old_s) <= cfg.margin:
        return Decision("dispute",
                        f"'{new.value}' and '{old.value}' claim the same date with comparable "
                        f"trust ({new_s:.2f} vs {old_s:.2f}); cannot decide, both flagged.",
                        ids, sc)
    if new.confidence <= cfg.tentative_confidence:
        return Decision("dispute",
                        f"'{new.value}' is a tentative claim (confidence {new.confidence:.2f}). It "
                        f"would win on score alone, but uncertain claims are never allowed to "
                        f"overwrite a belief automatically; flagged for human review.", ids, sc)
    return Decision("replace",
                    f"'{new.value}' (valid from {nvf}, score {new_s:.2f}) supersedes "
                    f"'{old.value}' (score {old_s:.2f}). Old value is now historical.", ids, sc)
