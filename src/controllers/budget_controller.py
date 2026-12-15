"""
=========================================================================
[P5-12] Controller: BudgetController (FR-13 — Itemized Club Budget Ledger)
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
=========================================================================
What needs to be built here (per SRS FR-13, UC-17 & SDD Table 4.1 / Fig 4.2):
- Blueprint: budget_bp = Blueprint("budget", __name__, url_prefix="/api/clubs")
- Endpoints to implement:
  1. GET /api/clubs/<int:club_id>/budget  [@require_club_officer]
     - Allows club officers (Treasurer, President, etc.) to audit itemized financial ledger.
     - Calls BudgetEntry.listByClub(club_id) and BudgetEntry.getBalance(club_id).
     - Returns 200 OK: {entries: [...], summary: {totalAllocations, totalExpenses, budgetBalance}}.
  2. POST /api/clubs/<int:club_id>/budget  [@require_club_treasurer]
     - Exclusive to Club Treasurer (or President if authorized per club policy; enforce via
       @require_club_treasurer in auth_controller.py).
     - Body: {entryType: 'ALLOCATION'|'EXPENSE', amount, description, entryDate}
     - Calls BudgetEntry.add(); returns 201 Created with {entry, summary, budgetWarning}.
  3. GET /api/clubs/<int:club_id>/budget/balance  [@require_club_officer]
     - Lightweight balance derivation endpoint returning Club.getBudgetBalance(club_id).

Notes:
- Enforce positive amount (> 0); return 400 on invalid/negative amounts.
- Never conduct live financial/banking transactions (bookkeeping ledger only).
=========================================================================
"""
