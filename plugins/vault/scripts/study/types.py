"""study/types.py —— Shared data contract for the study engine.

Every study module imports its records from here. Records are frozen
dataclasses: sequences inside them are tuples, mappings are plain dicts that
callers must not mutate. Dates are `datetime.date`, timestamps are integer
epoch seconds (UTC).
"""

from __future__ import annotations

import dataclasses
import datetime
import json
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

KINDS = ("card", "concept", "problem")
RESULTS = ("correct", "partial", "wrong")
ERROR_CLASSES = ("concept", "method", "execution")
GRADERS = ("agent", "self")
GRADE_STATUSES = ("pending", "committed", "superseded")
MODES = ("auto", "request", "exam", "sort")
BUNDLE_KINDS = ("single", "group", "nested")
SECTORS = ("need", "love")

EVERGREEN_LABEL = "evergreen"


@dataclass(frozen=True)
class Item:
    """One retrievable row of `srs_cards`, with its resolved concept links."""

    card_id: str
    kind: str                       # one of KINDS
    doc_path: str                   # vault-relative POSIX path of the source note
    deck: str
    question: str
    state: int                      # srs.fsrs.State value; -1 means suspended
    stability: float
    difficulty: float
    last_review_ts: Optional[int]
    due_ts: int
    reps: int = 0
    lapses: int = 0
    concepts: Tuple[str, ...] = ()  # vault-relative paths of linked 20_Concepts notes


@dataclass(frozen=True)
class Checkpoint:
    """A dated study scope declared in a PURSUIT.md."""

    pursuit_id: str
    pursuit_path: str               # vault-relative path of the PURSUIT.md
    event: str
    start: datetime.date
    end: Optional[datetime.date]    # window end; None for a single date
    covers: Tuple[str, ...]         # resolved vault-relative note paths or folder paths
    weight: float = 1.0             # milestone weight x pursuit study-weight
    implicit: bool = False          # True for the pursuit's target-date checkpoint
    sector: str = "need"            # one of SECTORS: pursuits are "need", interest hubs "love"


@dataclass(frozen=True)
class Agenda:
    ref_date: datetime.date
    checkpoints: Tuple[Checkpoint, ...]
    weekly_weights: Dict[str, float] = field(default_factory=dict)  # pursuit_id -> multiplier
    tilt: Dict[str, float] = field(default_factory=dict)            # pursuit_id -> multiplier, today only
    warnings: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ScoreTerm:
    """One checkpoint's contribution to an item's score. `why` prints these."""

    label: str                      # checkpoint event, or EVERGREEN_LABEL
    pursuit_id: str                 # "" for the evergreen term
    horizon: datetime.date
    weight: float                   # effective weight after weekly and tilt layers
    recall_without: float           # predicted recall at horizon with no review now
    recall_with: float              # expected recall at horizon if reviewed now
    gain: float                     # recall_with - recall_without
    contribution: float             # weight * time_discount * gain


@dataclass(frozen=True)
class ScoredItem:
    item: Item
    score: float                    # sum(term.contribution) / cost_minutes
    cost_minutes: float
    recall_now: float               # current predicted recall; 0.0 for new items
    terms: Tuple[ScoreTerm, ...]


@dataclass(frozen=True)
class Slot:
    role: str                       # "anchor", "member", or a slot name such as "gre-quant"
    card_id: str


@dataclass(frozen=True)
class Bundle:
    """One task the operator answers once; each slot is graded separately."""

    bundle_id: str
    kind: str                       # one of BUNDLE_KINDS
    slots: Tuple[Slot, ...]
    est_minutes: float
    label: str = ""                 # meaning-group label for "group" bundles


@dataclass(frozen=True)
class Block:
    """About `block_items` items in plan order: the unit a session can stop at."""

    block_id: str
    bundle_ids: Tuple[str, ...]
    items: int
    est_minutes: float


@dataclass(frozen=True)
class SessionPlan:
    session_id: str
    mode: str                       # one of MODES
    created_ts: int
    seed: int
    budget_minutes: float
    deadline_ts: Optional[int]
    bundles: Tuple[Bundle, ...]
    scored: Dict[str, ScoredItem] = field(default_factory=dict)  # card_id -> breakdown
    notes: Tuple[str, ...] = ()     # deterministic notes, e.g. "anchor has no matching slot items"
    blocks: Tuple[Block, ...] = ()  # ordered blocks of ~20 items; stopping at a boundary drops only the tail
    reasons: Dict[str, str] = field(default_factory=dict)  # card_id -> why it is in the plan, where it sits
    sizing: Dict[str, Any] = field(default_factory=dict)   # how the plan's minutes were chosen

    def card_ids(self) -> Tuple[str, ...]:
        return tuple(s.card_id for b in self.bundles for s in b.slots)


@dataclass(frozen=True)
class Verdict:
    """The agent's structured judgement of one answer part."""

    result: str                     # one of RESULTS
    hints_used: int                 # 0 none, 1 strike-1 probe, 2 strike-2 hint, 3 full reveal
    latency_s: float
    error_class: Optional[str] = None  # one of ERROR_CLASSES, when result != "correct"
    bug_type: Optional[int] = None     # 1..5 cognitive bug taxonomy, execution errors only


@dataclass(frozen=True)
class Grade:
    grade_id: Optional[int]
    session_id: str
    card_id: str
    grader: str                     # one of GRADERS
    rating: int                     # 1..4
    verdict: Optional[Verdict]
    rationale: str
    rubric: str
    confidence: Optional[float]
    latency_ms: int
    status: str                     # one of GRADE_STATUSES
    review_id: Optional[int]
    created_ts: int


def _default(obj: Any) -> Any:
    if isinstance(obj, (datetime.date, datetime.datetime)):
        return obj.isoformat()
    if isinstance(obj, (set, frozenset)):
        return sorted(obj)
    raise TypeError(f"not JSON serializable: {type(obj).__name__}")


def to_jsonable(obj: Any) -> Any:
    """Dataclasses (nested) to plain dicts; dates to ISO strings."""
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        obj = dataclasses.asdict(obj)
    return json.loads(json.dumps(obj, default=_default))


def to_json(obj: Any, indent: Optional[int] = None) -> str:
    return json.dumps(to_jsonable(obj), indent=indent, sort_keys=True)
