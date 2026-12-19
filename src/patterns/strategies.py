"""
=========================================================================
[B1D-03] BONUS 1D (+0.5 Grade — Pattern 3 of 3): Strategy Pattern
Owner: Abdelrahman Rabee (202400911) | Dedicated Branch: bonus/design-patterns
=========================================================================
What needs to be built here (Strategy Design Pattern):
Two architecturally justified, interchangeable business-rule strategy families:

1. Venue Slot Suggestion Strategies (Enhances FR-16 Venue Conflict Engine):
   - Abstract interface `VenueSlotStrategy(ABC)` with `suggest(venue_id, date, duration_mins, busy_slots)`.
   - `EarliestOpenSlotStrategy`: Returns the earliest open slots on the same day (08:00–21:00).
   - `SameTimeNextDaysStrategy`: Suggests the same requested timeslot on the next available days.

2. Event Recommendation Strategies (Powers FR-25 if Bonus 2 is claimed, or Dashboard Discovery):
   - Abstract interface `EventRecommendationStrategy(ABC)` with `rank(student, events, memberships)`.
   - `MajorMatchStrategy`: Prioritizes upcoming events matching `student.major`.
   - `ClubAffinityStrategy`: Prioritizes events hosted by clubs the student belongs to or follows.
   - `PopularityStrategy`: Ranks open events by fill ratio / registration momentum.
   - Context class `EventRecommender(strategy)` allowing runtime strategy switching via query param.

- Architectural Justification & Trade-Offs (for Bonus Report & Oral Defense):
  - Benefit: Open/Closed Principle — new ranking or slot-finding policies plug in without
    editing controller conditionals.
  - Trade-off: Slightly more classes/wiring than a single if/elif block.
=========================================================================
"""
