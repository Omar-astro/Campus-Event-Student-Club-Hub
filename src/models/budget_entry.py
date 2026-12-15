"""
=========================================================================
[P5-08] Model: BudgetEntry (FR-13 — Itemized Club Budget Ledger)
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
=========================================================================
What needs to be built here (per SRS FR-13, UC-17 & SDD Section 4.2.2 / 4.4.3):
- Table: BudgetEntry (entryID, club_id, treasurer_id, entryType, amount, description, entryDate)
- IMPORTANT Schema Alignment ([P5-01]):
  - SRS/SDD specifies entryType IN ('ALLOCATION', 'EXPENSE'); deployment/schema.sql currently
    uses ('INCOME', 'EXPENSE'). Align schema CHECK constraint & accept/normalize 'ALLOCATION'
    (and optionally alias 'INCOME' -> 'ALLOCATION') consistently across DB, Model, and UI.
- Class: BudgetEntry
  Methods to implement:
  1. validate(entry_type, amount, description, entry_date):
     - Enforce entry_type in ('ALLOCATION', 'EXPENSE').
     - Enforce amount > 0 (positive numeric value; reject <= 0 or non-numeric).
     - Enforce non-empty description (<= 200 chars) and valid ISO date (YYYY-MM-DD).
  2. add(club_id, treasurer_id, entry_type, amount, description, entry_date, override_warning=False):
     - Run validate().
     - Compute current balance = getBalance(club_id); if entry_type == 'EXPENSE' and amount > balance,
       attach a warning flag (budgetWarning=True) while still allowing authorized executive logging
       (per UC-17 Extension 4a).
     - Insert row inside write_transaction() and return entry dict + updated derived balance.
  3. listByClub(club_id):
     - Return itemized ledger entries ordered by entryDate DESC, entryID DESC with treasurer fullName.
  4. getBalance(club_id):
     - NEVER store budgetBalance in Club; always derive dynamically via SQL:
       COALESCE(SUM(CASE WHEN entryType IN ('ALLOCATION', 'INCOME') THEN amount ELSE -amount END), 0.0)
     - Return dict: {totalAllocations, totalExpenses, budgetBalance, entryCount}.

Notes:
- Bookkeeping ledger only; zero external banking or payment gateway integration (SRS Out-of-Scope).
=========================================================================
"""
