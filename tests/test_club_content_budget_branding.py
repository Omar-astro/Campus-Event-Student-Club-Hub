"""
=========================================================================
[P5-17] Automated Tests: Club Announcements, Budget Ledger, Q&A & Branding
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
Covers: FR-13, FR-14, FR-15
=========================================================================
Test cases to implement using pytest + conftest.py client fixture:
1. FR-13 Announcements:
   - Officer publishes normal and pinned announcements; GET /api/clubs/<id>/announcements
     returns pinned notices strictly above unpinned notices.
   - Blank title or content returns 400; non-officer student receives 403.
   - Pin/unpin toggle updates ordering immediately.
2. FR-13 Itemized Budget Ledger:
   - Club Treasurer logs ALLOCATION and EXPENSE entries; derived budgetBalance equals
     SUM(allocations) - SUM(expenses) dynamically.
   - Negative or zero amount is rejected with 400.
   - Expense exceeding current balance logs with budgetWarning=True (UC-17 Ext 4a).
   - Regular non-treasurer student receives 403 on POST /api/clubs/<id>/budget.
3. FR-14 Club Q&A Forum & Resolution:
   - Authenticated student submits question (201, isResolved=False).
   - Authorized club officer posts authoritative reply linking officer_id & timestamp.
   - Officer marks answered thread Resolved (isResolved=True, moves to archive filter).
   - Unanswered thread cannot be marked resolved (400).
4. FR-15 Club Showcase Branding & Recruitment:
   - Officer updates mission, vision, meetingSchedule, contactEmail (200); showcase reflects immediately.
   - Officer uploads valid < 2MB PNG/JPG banner (200); oversized (> 2MB) or invalid MIME rejected (400/413).
   - Officer toggles recruitmentStatus OPEN -> CLOSED; public showcase disables join & apply returns 403.
=========================================================================
"""
