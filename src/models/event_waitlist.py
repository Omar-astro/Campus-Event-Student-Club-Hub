"""
=========================================================================
[B2-02a] BONUS 2 (+1.0 Grade): Model EventWaitlist (PROPOSED FR-21)
Owner: Abdelrahman Rabee (202400911) | Dedicated Branch: bonus/req-evolution
STATUS: [PROPOSED — CONFIRM OR REPLACE BEFORE IMPLEMENTING]
=========================================================================
What needs to be built here (if proposed FR-21 is confirmed):
- Table: EventWaitlist (waitlistID, student_id, event_id, joinedAt, status)
- Methods:
  1. joinWaitlist(student_id, event_id):
     - Only allowed when event is FULL (availableSeats == 0) and student is not already registered/waiting.
     - Insert row with status='WAITING' inside write_transaction(); return queue position (1-based).
  2. leaveWaitlist(student_id, event_id):
     - Mark status='CANCELLED'.
  3. promoteNextInLine(conn, event_id):
     - Hook called atomically inside EventRegistration.withdraw()!
     - Picks earliest WAITING student (ORDER BY joinedAt ASC, waitlistID ASC LIMIT 1).
     - Marks waitlist row PROMOTED, creates EventRegistration with unique ticketCode,
       and returns promoted student email + ticketCode so controller sends promotion alert email.
  4. getQueuePosition(student_id, event_id) & listWaitlistForEvent(event_id).
=========================================================================
"""
