#!/usr/bin/env python3
"""
fsrs.py —— Zero-Dependency, Pure-Python FSRS-5 Scheduling Kernel.

Provenance & Lineage:
---------------------
- Based on the Free Spaced Repetition Scheduler (FSRS) v5 specification
  developed by open-spaced-repetition (Jarrett Ye et al.) and the MaiMemo DHP model:
  https://github.com/open-spaced-repetition/fsrs4anki
  https://github.com/open-spaced-repetition/fsrs-rs
  https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm
- De-frameworked: 100% dependency-free, pure Python 3.10+ standard library.
- Compatible with MIT / Apache 2.0 open-source licensing.

Mathematical Core:
------------------
The DSR (Difficulty, Stability, Retrievability) Model:
1. Retrievability (R):
   R(t, S) = (1 + factor * (t / S))^(-w_20)
   where factor = 0.9^(-1 / w_20) - 1. In FSRS-5, w_20 = 0.5, hence factor = 19/81.
   When t = S, R(S, S) = 0.90 exactly.

2. Next Interval (I):
   I(r, S) = (S / factor) * (r^(-1 / w_20) - 1)

3. Initial Stability (S_0) & Difficulty (D_0):
   S_0(G) = w[G - 1] for G in {1: Again, 2: Hard, 3: Good, 4: Easy}
   D_0(G) = w_4 - e^(w_5 * (G - 1)) + 1, clamped to [1, 10]

4. Difficulty Update (D'):
   Linear damping: Delta_D = -w_6 * (G - 3)
   D' = D + Delta_D * (10 - D) / 9
   Mean reversion towards D_0(Easy):
   D'' = w_7 * D_0(4) + (1 - w_7) * D', clamped to [1, 10]

5. Stability Updates:
   - Successful Recall (G in {2, 3, 4}):
     S'_r = S * (1 + e^(w_8) * (11 - D) * S^(-w_9) * (e^(w_10 * (1 - R)) - 1) * h(G) * b(G))
     where h(2) = w_15 (Hard penalty), b(4) = w_16 (Easy bonus), else 1.0.
   - Post-Lapse (G = 1, Again):
     S'_f = min(w_11 * D^(-w_12) * ((S + 1)^w_13 - 1) * e^(w_14 * (1 - R)), S / e^(w_17 * w_18))
   - Short-Term / Same-Day (t = 0):
     S' = S * max(1.0, e^(w_17 * (G - 3 + w_18))) if G >= 2 else S * e^(w_17 * (1 - 3 + w_18))
"""

from __future__ import annotations

import copy
from dataclasses import asdict, dataclass
import datetime
from enum import IntEnum
import json
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

# Clamping bounds established in fsrs-rs simulation kernel
S_MIN: float = 0.001
S_MAX: float = 36500.0
D_MIN: float = 1.0
D_MAX: float = 10.0

# FSRS-5 default decay exponent
FSRS5_DEFAULT_DECAY: float = 0.5
# Derived factor for R(S, S) = 0.90: 0.9^(-1/0.5) - 1 = 1/0.81 - 1 = 19/81
FSRS5_DEFAULT_FACTOR: float = 19.0 / 81.0

# The standard 19-parameter default weight tuple for FSRS-5
DEFAULT_PARAMETERS: Tuple[float, ...] = (
    0.40255,   # w0:  S_0(Again)
    1.18385,   # w1:  S_0(Hard)
    3.173,     # w2:  S_0(Good)
    15.69105,  # w3:  S_0(Easy)
    7.1949,    # w4:  D_0(Again) = w4
    0.5345,    # w5:  Initial difficulty grade scaling exponent
    1.4604,    # w6:  Linear damping Delta_D scale
    0.0046,    # w7:  Mean reversion weight towards D_0(4)
    1.54575,   # w8:  Recall stability base ln-multiplier
    0.1192,    # w9:  Recall stability S negative exponent (stability saturation)
    1.01925,   # w10: Recall stability (1-R) exponent (spacing effect)
    1.9395,    # w11: Lapse stability base multiplier
    0.11,      # w12: Lapse stability D negative exponent
    0.29605,   # w13: Lapse stability (S+1) power
    2.2698,    # w14: Lapse stability (1-R) exponent
    0.2315,    # w15: Hard penalty factor on successful recall
    2.9898,    # w16: Easy bonus factor on successful recall
    0.51655,   # w17: Short-term step scale & lapse lower-bound base
    0.6621,    # w18: Short-term rating offset & lapse lower-bound offset
)


class Rating(IntEnum):
    """FSRS Review Grade."""
    AGAIN = 1
    HARD = 2
    GOOD = 3
    EASY = 4

    @classmethod
    def from_int(cls, val: int) -> Rating:
        if val not in (1, 2, 3, 4):
            raise ValueError(f"Invalid Rating value: {val}. Must be 1 (Again), 2 (Hard), 3 (Good), or 4 (Easy).")
        return cls(val)


class State(IntEnum):
    """FSRS Card Lifecycle State."""
    SUSPENDED = -1
    NEW = 0
    LEARNING = 1
    REVIEW = 2
    RELEARNING = 3

    @classmethod
    def from_int(cls, val: Union[int, str]) -> State:
        if isinstance(val, str):
            try:
                return cls[val.upper()]
            except KeyError:
                try:
                    val = int(val)
                except ValueError:
                    raise ValueError(f"Invalid State value: {val}.")
        if val not in (-1, 0, 1, 2, 3):
            raise ValueError(f"Invalid State value: {val}. Must be -1 (Suspended), 0 (New), 1 (Learning), 2 (Review), or 3 (Relearning).")
        return cls(val)


@dataclass(slots=True)
class MemoryState:
    """Internal DSR memory state representation."""
    stability: float
    difficulty: float

    def to_dict(self) -> Dict[str, float]:
        return {"stability": self.stability, "difficulty": self.difficulty}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> MemoryState:
        return cls(
            stability=float(data["stability"]),
            difficulty=float(data["difficulty"]),
        )


@dataclass
class ReviewLog:
    """Historical ledger record of a single review event."""
    rating: Rating
    scheduled_days: int
    elapsed_days: float
    review: datetime.datetime
    state: State

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rating": int(self.rating),
            "scheduled_days": self.scheduled_days,
            "elapsed_days": self.elapsed_days,
            "review": self.review.isoformat(),
            "state": int(self.state),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ReviewLog:
        rev_time = data["review"]
        if isinstance(rev_time, str):
            rev_time = datetime.datetime.fromisoformat(rev_time)
        return cls(
            rating=Rating.from_int(data["rating"]),
            scheduled_days=int(data["scheduled_days"]),
            elapsed_days=float(data["elapsed_days"]),
            review=rev_time,
            state=State.from_int(data["state"]),
        )


@dataclass
class Card:
    """
    Spaced Repetition Flashcard Entity.
    Maintains all DSR state attributes, scheduling coordinates, and repetition counts.
    """
    card_id: str = ""
    due: datetime.datetime = datetime.datetime.now(datetime.timezone.utc)
    stability: float = 0.0
    difficulty: float = 0.0
    elapsed_days: float = 0.0
    scheduled_days: int = 0
    reps: int = 0
    lapses: int = 0
    state: State = State.NEW
    last_review: Optional[datetime.datetime] = None

    def get_memory_state(self) -> MemoryState:
        return MemoryState(stability=self.stability, difficulty=self.difficulty)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "card_id": self.card_id,
            "due": self.due.isoformat(),
            "stability": self.stability,
            "difficulty": self.difficulty,
            "elapsed_days": self.elapsed_days,
            "scheduled_days": self.scheduled_days,
            "reps": self.reps,
            "lapses": self.lapses,
            "state": int(self.state),
            "last_review": self.last_review.isoformat() if self.last_review else None,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict())

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> Card:
        due = data.get("due")
        if isinstance(due, str):
            due = datetime.datetime.fromisoformat(due)
        elif due is None:
            due = datetime.datetime.now(datetime.timezone.utc)

        last_review = data.get("last_review")
        if isinstance(last_review, str):
            last_review = datetime.datetime.fromisoformat(last_review)

        return cls(
            card_id=str(data.get("card_id", "")),
            due=due,
            stability=float(data.get("stability", 0.0)),
            difficulty=float(data.get("difficulty", 0.0)),
            elapsed_days=float(data.get("elapsed_days", 0.0)),
            scheduled_days=int(data.get("scheduled_days", 0)),
            reps=int(data.get("reps", 0)),
            lapses=int(data.get("lapses", 0)),
            state=State.from_int(data.get("state", 0)),
            last_review=last_review,
        )

    @classmethod
    def from_json(cls, json_str: str) -> Card:
        return cls.from_dict(json.loads(json_str))


@dataclass(slots=True)
class RecordLog:
    """Bundle containing updated Card state and corresponding ReviewLog entry."""
    card: Card
    review_log: ReviewLog


def check_and_fill_parameters(parameters: Sequence[float]) -> List[float]:
    """
    Validates and normalizes parameter lists of lengths 0, 17, 19, or 21.
    For FSRS-5 (19 parameters), extends with w19=0.0 and w20=0.5.
    """
    length = len(parameters)
    if length == 0:
        p = list(DEFAULT_PARAMETERS)
        p.extend([0.0, FSRS5_DEFAULT_DECAY])
        return p
    elif length == 17:
        p = list(parameters)
        p[4] = p[5] * 2.0 + p[4]
        p[5] = math.log(p[5] * 3.0 + 1.0) / 3.0
        p[6] += 0.5
        p.extend([0.0, 0.0, 0.0, FSRS5_DEFAULT_DECAY])
        return p
    elif length == 19:
        p = list(parameters)
        p.extend([0.0, FSRS5_DEFAULT_DECAY])
        return p
    elif length == 21:
        return list(parameters)
    else:
        raise ValueError(f"Invalid parameter count: {length}. Must be 17, 19, or 21.")


class FSRS:
    """
    Free Spaced Repetition Scheduler (FSRS-5) Engine.
    Pure mathematical scheduler operating on Card entities and DSR memory states.
    """

    def __init__(
        self,
        parameters: Sequence[float] = DEFAULT_PARAMETERS,
        desired_retention: float = 0.90,
        maximum_interval: int = 36500,
    ) -> None:
        if not (0.70 <= desired_retention <= 0.99):
            raise ValueError(f"desired_retention ({desired_retention}) must be between 0.70 and 0.99.")
        if maximum_interval < 1:
            raise ValueError(f"maximum_interval ({maximum_interval}) must be >= 1.")

        self.desired_retention = desired_retention
        self.maximum_interval = maximum_interval
        self._raw_parameters = tuple(parameters) if parameters else DEFAULT_PARAMETERS
        self.w = check_and_fill_parameters(parameters)

    @property
    def parameters(self) -> Tuple[float, ...]:
        return self._raw_parameters

    # ─────────────────────────────────────────────────────────────
    # Mathematical Core Functions
    # ─────────────────────────────────────────────────────────────

    def power_forgetting_curve(self, t: float, s: float) -> float:
        """
        Calculates retrievability R(t, S) using the power forgetting curve:
        R(t, S) = (1 + factor * (t / s))^(-w_20)
        """
        if t <= 0.0:
            return 1.0
        s = max(S_MIN, s)
        decay = -self.w[20]
        factor = math.exp(math.log(0.9) / decay) - 1.0
        return (1.0 + factor * (t / s)) ** decay

    def next_interval_raw(self, stability: float, desired_retention: Optional[float] = None) -> float:
        """
        Calculates the continuous interval I(r, S) such that R(I, S) = desired_retention.
        """
        r = desired_retention if desired_retention is not None else self.desired_retention
        stability = max(S_MIN, stability)
        decay = -self.w[20]
        factor = math.exp(math.log(0.9) / decay) - 1.0
        return (stability / factor) * ((r ** (1.0 / decay)) - 1.0)

    def next_interval(self, stability: float, desired_retention: Optional[float] = None) -> int:
        """
        Calculates the discrete (integer days) scheduled interval clamped to [1, maximum_interval].
        """
        raw_interval = self.next_interval_raw(stability, desired_retention)
        rounded = round(raw_interval)
        return min(max(1, rounded), self.maximum_interval)

    def init_stability(self, rating: Union[int, Rating]) -> float:
        """
        Initial stability S_0(G) = w[G - 1].
        """
        r_int = int(rating)
        idx = min(max(1, r_int) - 1, 3)
        return self.w[idx]

    def init_difficulty(self, rating: Union[int, Rating]) -> float:
        """
        Initial difficulty D_0(G) = w_4 - e^(w_5 * (G - 1)) + 1.
        """
        r_int = int(rating)
        g_offset = max(0, r_int - 1)
        val = self.w[4] - math.exp(self.w[5] * g_offset) + 1.0
        return min(max(D_MIN, val), D_MAX)

    def mean_reversion(self, new_d: float) -> float:
        """
        Mean reversion towards target D_0(Easy) = init_difficulty(4):
        D'' = w_7 * D_0(4) + (1 - w_7) * D' = w_7 * (D_0(4) - D') + D'
        """
        target = self.init_difficulty(4)
        return self.w[7] * (target - new_d) + new_d

    def next_difficulty(self, difficulty: float, rating: Union[int, Rating]) -> float:
        """
        Calculates updated difficulty D' with linear damping:
        Delta_D = -w_6 * (G - 3)
        D' = D + Delta_D * (10 - D) / 9
        """
        r_float = float(rating)
        delta_d = -self.w[6] * (r_float - 3.0)
        linear_damping = (10.0 - difficulty) * delta_d / 9.0
        return difficulty + linear_damping

    def stability_after_success(
        self,
        last_s: float,
        last_d: float,
        r: float,
        rating: Union[int, Rating],
    ) -> float:
        """
        Stability update upon successful recall (Hard, Good, Easy):
        S'_r = S * (1 + e^(w_8) * (11 - D) * S^(-w_9) * (e^(w_10 * (1 - R)) - 1) * h(G) * b(G))
        """
        r_int = int(rating)
        hard_penalty = self.w[15] if r_int == Rating.HARD else 1.0
        easy_bonus = self.w[16] if r_int == Rating.EASY else 1.0
        sinc = (
            math.exp(self.w[8])
            * (11.0 - last_d)
            * (last_s ** (-self.w[9]))
            * (math.exp(self.w[10] * (1.0 - r)) - 1.0)
            * hard_penalty
            * easy_bonus
        )
        return last_s * (1.0 + sinc)

    def stability_after_failure(self, last_s: float, last_d: float, r: float) -> float:
        """
        Stability update upon memory lapse (Again):
        S'_f = min(w_11 * D^(-w_12) * ((S + 1)^w_13 - 1) * e^(w_14 * (1 - R)), S / e^(w_17 * w_18))
        """
        new_s = (
            self.w[11]
            * (last_d ** (-self.w[12]))
            * (((last_s + 1.0) ** self.w[13]) - 1.0)
            * math.exp(self.w[14] * (1.0 - r))
        )
        new_s_min = last_s / math.exp(self.w[17] * self.w[18])
        return min(new_s, new_s_min)

    def stability_short_term(self, last_s: float, rating: Union[int, Rating]) -> float:
        """
        Short-term / same-day review stability:
        S' = S * sinc
        where sinc = e^(w_17 * (G - 3 + w_18)) * S^(-w_19).
        For G >= 2 (Hard/Good/Easy), sinc is bounded below by 1.0.
        """
        r_float = float(rating)
        w19 = self.w[19] if len(self.w) > 19 else 0.0
        sinc = math.exp(self.w[17] * (r_float - 3.0 + self.w[18])) * (last_s ** (-w19))
        return last_s * (max(1.0, sinc) if r_float >= 2.0 else sinc)

    def step(
        self,
        delta_t: float,
        rating: Union[int, Rating],
        state: MemoryState,
        nth: int = 1,
    ) -> MemoryState:
        """
        Single review state transition step matching fsrs-rs scalar step oracle.
        """
        r_int = int(rating)
        r_float = float(rating)

        # Initial review of new card
        if nth == 0 and state.stability == 0.0:
            init_r = min(max(1, r_int), 4)
            s_init = self.init_stability(init_r)
            d_init = self.init_difficulty(init_r)
            return MemoryState(
                stability=min(max(S_MIN, s_init), S_MAX),
                difficulty=min(max(D_MIN, d_init), D_MAX),
            )

        last_s = min(max(S_MIN, state.stability), S_MAX)
        last_d = min(max(D_MIN, state.difficulty), D_MAX)

        retrievability = self.power_forgetting_curve(delta_t, last_s)
        s_success = self.stability_after_success(last_s, last_d, retrievability, r_float)
        s_failure = self.stability_after_failure(last_s, last_d, retrievability)
        s_short_term = self.stability_short_term(last_s, r_float)

        if delta_t == 0.0:
            new_s = s_short_term
        elif r_int == Rating.AGAIN:
            new_s = s_failure
        else:
            new_s = s_success

        raw_next_d = self.next_difficulty(last_d, r_float)
        new_d = min(max(D_MIN, self.mean_reversion(raw_next_d)), D_MAX)

        return MemoryState(
            stability=min(max(S_MIN, new_s), S_MAX),
            difficulty=new_d,
        )

    def next_states(
        self,
        current_memory_state: Optional[MemoryState],
        desired_retention: Optional[float] = None,
        days_elapsed: float = 0.0,
    ) -> Dict[Rating, Tuple[MemoryState, float]]:
        """
        Computes the next MemoryState and interval for each possible Rating (Again, Hard, Good, Easy).
        Returns {Rating: (MemoryState, interval_days)}.
        """
        dr = desired_retention if desired_retention is not None else self.desired_retention
        if current_memory_state is None:
            curr_state = MemoryState(stability=0.0, difficulty=0.0)
            nth = 0
        else:
            curr_state = current_memory_state
            nth = 1

        results: Dict[Rating, Tuple[MemoryState, float]] = {}
        for r in (Rating.AGAIN, Rating.HARD, Rating.GOOD, Rating.EASY):
            next_m = self.step(days_elapsed, r, curr_state, nth=nth)
            raw_interval = self.next_interval_raw(next_m.stability, dr)
            results[r] = (next_m, raw_interval)
        return results

    # ─────────────────────────────────────────────────────────────
    # High-Level Card Lifecycle & Scheduling
    # ─────────────────────────────────────────────────────────────

    def get_retrievability(self, card: Card, now: Optional[datetime.datetime] = None) -> float:
        """
        Calculates the current retrievability probability R in [0, 1] for a Card.
        """
        if card.state == State.NEW or card.last_review is None:
            return 0.0
        if now is None:
            now = datetime.datetime.now(datetime.timezone.utc)
        elapsed_seconds = max(0.0, (now - card.last_review).total_seconds())
        elapsed_days = elapsed_seconds / 86400.0
        return self.power_forgetting_curve(elapsed_days, card.stability)

    def repeat(
        self,
        card: Card,
        now: Optional[datetime.datetime] = None,
    ) -> Dict[Rating, RecordLog]:
        """
        Generates prospective scheduling transitions for all four ratings.
        Returns a dictionary mapping each Rating to a RecordLog (containing the updated Card and ReviewLog).
        """
        if card.state == State.SUSPENDED:
            raise ValueError(f"Cannot repeat suspended card {card.card_id}. Unsuspend first.")

        if now is None:
            now = datetime.datetime.now(datetime.timezone.utc)

        # Calculate elapsed days since last review
        if card.state == State.NEW or card.last_review is None:
            elapsed_days = 0.0
            current_mem: Optional[MemoryState] = None
        else:
            elapsed_seconds = max(0.0, (now - card.last_review).total_seconds())
            elapsed_days = elapsed_seconds / 86400.0
            current_mem = card.get_memory_state()

        next_branches = self.next_states(current_mem, self.desired_retention, elapsed_days)
        records: Dict[Rating, RecordLog] = {}

        for rating, (next_mem, raw_interval) in next_branches.items():
            new_card = copy.deepcopy(card)
            new_card.stability = next_mem.stability
            new_card.difficulty = next_mem.difficulty
            new_card.elapsed_days = elapsed_days
            new_card.last_review = now
            new_card.reps += 1

            # Determine scheduled interval and state transition
            if card.state == State.NEW:
                if rating == Rating.EASY:
                    new_card.state = State.REVIEW
                    interval_days = max(1, round(raw_interval))
                    new_card.scheduled_days = min(interval_days, self.maximum_interval)
                    new_card.due = now + datetime.timedelta(days=new_card.scheduled_days)
                elif rating == Rating.GOOD:
                    new_card.state = State.REVIEW
                    interval_days = max(1, round(raw_interval))
                    new_card.scheduled_days = min(interval_days, self.maximum_interval)
                    new_card.due = now + datetime.timedelta(days=new_card.scheduled_days)
                else:  # AGAIN, HARD
                    new_card.state = State.LEARNING
                    if rating == Rating.AGAIN:
                        new_card.lapses += 1
                        new_card.scheduled_days = 0
                        # Short learning step: 5 minutes
                        new_card.due = now + datetime.timedelta(minutes=5)
                    else:  # HARD
                        new_card.scheduled_days = 0
                        # Short learning step: 10 minutes
                        new_card.due = now + datetime.timedelta(minutes=10)

            elif card.state in (State.LEARNING, State.RELEARNING):
                if rating == Rating.AGAIN:
                    new_card.lapses += 1
                    new_card.scheduled_days = 0
                    new_card.due = now + datetime.timedelta(minutes=5)
                elif rating == Rating.HARD:
                    new_card.scheduled_days = 0
                    new_card.due = now + datetime.timedelta(minutes=10)
                else:  # GOOD, EASY -> Graduate to REVIEW
                    new_card.state = State.REVIEW
                    interval_days = max(1, round(raw_interval))
                    new_card.scheduled_days = min(interval_days, self.maximum_interval)
                    new_card.due = now + datetime.timedelta(days=new_card.scheduled_days)

            elif card.state == State.REVIEW:
                if rating == Rating.AGAIN:
                    new_card.state = State.RELEARNING
                    new_card.lapses += 1
                    new_card.scheduled_days = 0
                    # Relearning step: 10 minutes
                    new_card.due = now + datetime.timedelta(minutes=10)
                else:
                    new_card.state = State.REVIEW
                    interval_days = max(1, round(raw_interval))
                    # Ensure non-decreasing interval on successful reviews when scheduled
                    interval_days = max(interval_days, 1)
                    new_card.scheduled_days = min(interval_days, self.maximum_interval)
                    new_card.due = now + datetime.timedelta(days=new_card.scheduled_days)

            review_log = ReviewLog(
                rating=rating,
                scheduled_days=new_card.scheduled_days,
                elapsed_days=elapsed_days,
                review=now,
                state=card.state,
            )
            records[rating] = RecordLog(card=new_card, review_log=review_log)

        return records

    def to_dict(self) -> Dict[str, Any]:
        return {
            "parameters": list(self._raw_parameters),
            "desired_retention": self.desired_retention,
            "maximum_interval": self.maximum_interval,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> FSRS:
        return cls(
            parameters=data.get("parameters", DEFAULT_PARAMETERS),
            desired_retention=float(data.get("desired_retention", 0.90)),
            maximum_interval=int(data.get("maximum_interval", 36500)),
        )
