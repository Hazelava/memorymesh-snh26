"""Data model for MemoryMesh: a bitemporal, provenance-tracked fact."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

# A fact in one of these states is "believed to be true right now" (if open-ended).
ACTIVE = ("current", "disputed", "needs_review")


@dataclass
class Fact:
    entity: str                      # canonical (normalized) entity key
    attribute: str                   # canonical attribute key
    value: str
    display_entity: str = ""         # entity as originally written
    context: str = "global"          # e.g. production / staging
    source: str = "unknown"          # free-text provenance label
    source_type: str = "unknown"     # drives the trust score
    trust: float = 0.4               # reliability of the source (0..1)
    confidence: float = 0.8          # confidence in this specific claim (0..1)
    # Valid time: when the fact is true in the real world.
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    # Transaction time: when the system learned / stopped believing it.
    recorded_at: Optional[str] = None
    superseded_at: Optional[str] = None
    status: str = "current"          # current|historical|disputed|needs_review|rejected
    supersedes: Optional[int] = None
    depends_on: list = field(default_factory=list)       # ids of facts this relies on
    corroborated_by: list = field(default_factory=list)  # extra sources that agree
    reason: str = ""                 # why the engine treated it this way
    id: Optional[int] = None


@dataclass
class Decision:
    action: str                      # add|confirm|replace|modify|coexist|reject|dispute|backfill
    reason: str
    affected_ids: list = field(default_factory=list)
    scores: dict = field(default_factory=dict)
    flagged_ids: list = field(default_factory=list)  # dependents marked needs_review
