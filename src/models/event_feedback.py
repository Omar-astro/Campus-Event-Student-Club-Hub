"""
=========================================================================
[B2-02b] BONUS 2 (+1.0 Grade): Model EventFeedback (PROPOSED FR-22)
Owner: Ahmad Magdy (202400517) | Dedicated Branch: bonus/req-evolution
STATUS: [PROPOSED — CONFIRM OR REPLACE BEFORE IMPLEMENTING]
=========================================================================
What needs to be built here (if proposed FR-22 is confirmed):
- Table: EventFeedback (feedbackID, student_id, event_id, rating [1..5], comment [<=500], submittedAt)
- Methods:
  1. submit(student_id, event_id, rating, comment=None):
     - Validate student attended (EventRegistration.attendanceStatus == 'PRESENT' or status == 'REGISTERED'
       for completed event) and has not already submitted feedback (UNIQUE(student_id, event_id) -> 409).
     - Validate rating is int in 1..5 and comment <= 500 chars.
  2. getSummaryForEvent(event_id):
     - Derive avgRating (ROUND(AVG(rating), 2)), reviewCount, starHistogram (1..5 counts) dynamically.
  3. listReviewsForEvent(event_id):
     - Return reviews with student fullName, major, rating, comment, submittedAt.
=========================================================================
"""
