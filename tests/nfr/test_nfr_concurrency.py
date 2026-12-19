"""
=========================================================================
[P5-41] NFR-5 Concurrency & Data Integrity Stress Verification
Owner: Abdelrahman Rabee (202400911) | Branch: feature/p5-proposals-charters-nfr
=========================================================================
What needs to be built here (per SRS Section 3.4 — NFR-5 Concurrency):
- Traces to: FR-07, FR-11, FR-16
- Pass Criteria to prove & document in FinalReport.pdf:
  1. 50 Simultaneous Last-Seat Bookings (FR-07):
     - Create an event with capacity=1 and 50 distinct seeded student accounts.
     - Fire 50 concurrent threads calling EventRegistration.create() (or POST /api/events/<id>/register).
     - Assert: EXACTLY 1 booking commits successfully; 49 fail with Capacity/Event Full;
       availableSeats == 0 (never negative); 0 unhandled database deadlocks.
  2. Concurrent Membership Review Collision (FR-11):
     - Two club officers simultaneously decide on the same PENDING application.
     - Assert: EXACTLY 1 commits; second receives Conflict (HTTP 409 "already processed").
  3. Simultaneous Event Proposal Venue Lock (FR-16):
     - Two clubs simultaneously propose the exact same venue, date, and timeslot.
     - Assert: EXACTLY 1 secures provisional PENDING hold; second receives VenueConflictError (409).
=========================================================================
"""
