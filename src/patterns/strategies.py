"""Bonus 1D (B1D-03) & Bonus 2 (FR-25): Strategy Design Pattern.

Implements the EventRecommendationStrategy family for FR-25 (Omar Ashraf),
while keeping the VenueSlotStrategy slot open for Abdelrahman Rabee.
"""

from abc import ABC, abstractmethod
from typing import Any


def _field(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _chrono_key(event: dict) -> tuple[str, str]:
    return (
        str(event.get("eventDate") or "9999-99-99"),
        str(event.get("startTime") or "99:99"),
    )


class EventRecommendationStrategy(ABC):
    """Strategy interface for ranking upcoming events for a student (FR-25)."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short identifier exposed via ?strategy= query parameter."""

    @abstractmethod
    def rank(
        self,
        student: Any,
        events: list[dict],
        memberships: list[dict],
    ) -> list[dict]:
        """Return shallow copies of events ordered from best to worst fit."""


class MajorMatchStrategy(EventRecommendationStrategy):
    """Prioritize open upcoming events aligning with the student's declared major."""

    @property
    def name(self) -> str:
        return "major"

    def rank(
        self,
        student: Any,
        events: list[dict],
        memberships: list[dict],
    ) -> list[dict]:
        raw_major = (_field(student, "major") or "").strip()
        major_lower = raw_major.lower()

        chronological = sorted((dict(ev) for ev in events), key=_chrono_key)

        def _score(ev: dict) -> tuple[int, int, int]:
            available = int(ev.get("availableSeats") or 0)
            is_open = 1 if available > 0 else 0
            if not major_lower:
                return (is_open, 0, 0)

            focus = str(ev.get("majorFocus") or "").strip().lower()
            category = str(ev.get("category") or "").strip().lower()
            title = str(ev.get("title") or "").strip().lower()
            desc = str(ev.get("description") or "").strip().lower()

            exact_focus = 1 if (focus and (major_lower == focus or major_lower in focus)) else 0
            text_match = 1 if (
                major_lower in category or major_lower in title or major_lower in desc
            ) else 0
            return (is_open, exact_focus, text_match)

        ranked = sorted(chronological, key=_score, reverse=True)
        for ev in ranked:
            score = _score(ev)
            ev["recommendationStrategy"] = self.name
            if score[1] > 0:
                ev["recommendationReason"] = f"Matches your major ({raw_major})"
            elif score[2] > 0:
                ev["recommendationReason"] = f"Related to {raw_major}"
            else:
                ev["recommendationReason"] = "Upcoming campus event"
        return ranked


class ClubAffinityStrategy(EventRecommendationStrategy):
    """Prioritize upcoming events hosted by clubs the student belongs to or applied to."""

    @property
    def name(self) -> str:
        return "club"

    def rank(
        self,
        student: Any,
        events: list[dict],
        memberships: list[dict],
    ) -> list[dict]:
        active_club_ids = {
            m.get("club_id") or m.get("clubID")
            for m in (memberships or [])
            if m.get("status") == "ACTIVE"
        }
        pending_club_ids = {
            m.get("club_id") or m.get("clubID")
            for m in (memberships or [])
            if m.get("status") == "PENDING"
        }

        chronological = sorted((dict(ev) for ev in events), key=_chrono_key)

        def _score(ev: dict) -> tuple[int, int, int]:
            cid = ev.get("club_id")
            available = int(ev.get("availableSeats") or 0)
            is_open = 1 if available > 0 else 0
            is_active = 1 if cid in active_club_ids else 0
            is_pending = 1 if cid in pending_club_ids else 0
            return (is_active, is_pending, is_open)

        ranked = sorted(chronological, key=_score, reverse=True)
        for ev in ranked:
            cid = ev.get("club_id")
            ev["recommendationStrategy"] = self.name
            if cid in active_club_ids:
                ev["recommendationReason"] = f"Hosted by your club ({ev.get('hostName') or 'Club'})"
            elif cid in pending_club_ids:
                ev["recommendationReason"] = "Hosted by a club you applied to"
            else:
                ev["recommendationReason"] = "Campus community event"
        return ranked


class PopularityStrategy(EventRecommendationStrategy):
    """Rank open upcoming events highest by capacity fill ratio and RSVP momentum."""

    @property
    def name(self) -> str:
        return "popularity"

    def rank(
        self,
        student: Any,
        events: list[dict],
        memberships: list[dict],
    ) -> list[dict]:
        chronological = sorted((dict(ev) for ev in events), key=_chrono_key)

        def _metrics(ev: dict) -> tuple[int, float, int]:
            capacity = int(ev.get("capacity") or 0)
            registered = int(ev.get("registeredCount") or 0)
            available = int(ev.get("availableSeats") or 0)
            is_open = 1 if available > 0 else 0
            ratio = min(1.0, max(0.0, registered / capacity)) if capacity > 0 else 0.0
            return (is_open, round(ratio, 4), registered)

        ranked = sorted(chronological, key=_metrics, reverse=True)
        for ev in ranked:
            _, ratio, registered = _metrics(ev)
            ev["recommendationStrategy"] = self.name
            pct = int(round(ratio * 100))
            ev["recommendationReason"] = (
                f"Trending: {pct}% filled ({registered} registered)"
                if registered > 0
                else "Open for registration"
            )
        return ranked


class EventRecommender:
    """Strategy Context supporting runtime policy selection via query parameter."""

    STRATEGY_MAP: dict[str, type[EventRecommendationStrategy]] = {
        "major": MajorMatchStrategy,
        "club": ClubAffinityStrategy,
        "popularity": PopularityStrategy,
    }

    def __init__(self, strategy: EventRecommendationStrategy | None = None) -> None:
        self._strategy: EventRecommendationStrategy = strategy or MajorMatchStrategy()

    @property
    def strategy(self) -> EventRecommendationStrategy:
        return self._strategy

    def set_strategy(self, strategy: EventRecommendationStrategy) -> None:
        self._strategy = strategy

    @classmethod
    def from_name(cls, strategy_name: str | None) -> "EventRecommender":
        key = (strategy_name or "major").strip().lower()
        strategy_cls = cls.STRATEGY_MAP.get(key)
        if strategy_cls is None:
            valid = ", ".join(cls.STRATEGY_MAP.keys())
            raise ValueError(f"Unknown recommendation strategy '{key}'. Expected one of: {valid}.")
        return cls(strategy=strategy_cls())

    def recommend(
        self,
        student: Any,
        events: list[dict],
        memberships: list[dict],
        limit: int = 6,
    ) -> list[dict]:
        safe_limit = max(1, min(int(limit), 20))
        return self._strategy.rank(student, events, memberships)[:safe_limit]


__all__ = [
    "EventRecommendationStrategy",
    "MajorMatchStrategy",
    "ClubAffinityStrategy",
    "PopularityStrategy",
    "EventRecommender",
]

# =========================================================================
# [B1D-03 — Abdelrahman Rabee (202400911)] Venue Slot Suggestion Strategies:
# Implement VenueSlotStrategy(ABC), EarliestOpenSlotStrategy, SameTimeNextDaysStrategy
# for FR-16 Venue Conflict Engine here and export them in __all__.
# =========================================================================
