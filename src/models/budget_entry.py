# BudgetEntry Domain Model (FR-13 / FR-15)
# Placeholder: P5-08

from datetime import date
from src.db import get_db_connection, write_transaction

STARTING_CLUB_BUDGET = 5000.0


def _ensure_budget_columns(conn):
    cols = {row["name"] for row in conn.execute("PRAGMA table_info(BudgetEntry)").fetchall()}
    if "allocation" not in cols:
        conn.execute("ALTER TABLE BudgetEntry ADD COLUMN allocation TEXT NOT NULL DEFAULT ''")
    if "note" not in cols:
        conn.execute("ALTER TABLE BudgetEntry ADD COLUMN note TEXT DEFAULT ''")


class BudgetEntry:
    # Validate budget entry fields
    @staticmethod
    def validate(entry_type, amount, allocation, note=None, entry_date=None):
        clean_type = (entry_type or "").strip().upper()
        if clean_type == "INCOME":
            clean_type = "ALLOCATION"
        if clean_type not in ("ALLOCATION", "EXPENSE"):
            raise ValueError("entryType must be ALLOCATION or EXPENSE.")

        try:
            num_amount = float(amount)
        except (TypeError, ValueError):
            raise ValueError("Amount must be a valid positive number.")
        if num_amount <= 0:
            raise ValueError("Amount must be greater than 0.")

        clean_alloc = (allocation or "").strip()
        if not clean_alloc or len(clean_alloc) > 200:
            raise ValueError("Allocation category is required and must be 200 characters or less.")

        clean_note = (note or "").strip()
        if len(clean_note) > 300:
            raise ValueError("Note must be 300 characters or less.")

        clean_date = (entry_date or "").strip() or date.today().isoformat()
        try:
            date.fromisoformat(clean_date)
        except ValueError:
            raise ValueError("entryDate must be a valid date in YYYY-MM-DD format.")

        return clean_type, round(num_amount, 2), clean_alloc, clean_note, clean_date

    # Add a new budget entry and return updated derived balance
    @staticmethod
    def add(club_id, treasurer_id, entry_type, amount, description=None, entry_date=None, allocation=None, note=None, override_warning=False):
        alloc_val = allocation if allocation is not None else description
        clean_type, num_amount, clean_alloc, clean_note, clean_date = BudgetEntry.validate(
            entry_type, amount, alloc_val, note, entry_date
        )

        current_summary = BudgetEntry.getBalance(club_id)
        if clean_type == "EXPENSE" and num_amount > current_summary["budgetBalance"]:
            raise ValueError(
                f"Rejected: Expense ({num_amount:.2f}) exceeds remaining club budget ({current_summary['budgetBalance']:.2f})."
            )
        budget_warning = False

        with write_transaction() as conn:
            _ensure_budget_columns(conn)
            club = conn.execute("SELECT clubID FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if club is None:
                raise LookupError("Club not found.")

            cur = conn.execute(
                """
                INSERT INTO BudgetEntry (club_id, treasurer_id, entryType, amount, allocation, note, description, entryDate)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (club_id, treasurer_id, clean_type, num_amount, clean_alloc, clean_note, clean_alloc, clean_date),
            )
            row = conn.execute(
                """
                SELECT b.*, s.fullName AS treasurerName
                FROM BudgetEntry b
                JOIN Student s ON s.studentID = b.treasurer_id
                WHERE b.entryID = ?
                """,
                (cur.lastrowid,),
            ).fetchone()

        updated_summary = BudgetEntry.getBalance(club_id)
        return {
            "entry": dict(row),
            "summary": updated_summary,
            "budgetWarning": budget_warning,
        }

    # Delete a budget entry belonging to a club
    @staticmethod
    def delete(entry_id, club_id):
        with write_transaction() as conn:
            row = conn.execute(
                "SELECT entryID FROM BudgetEntry WHERE entryID = ? AND club_id = ?",
                (entry_id, club_id),
            ).fetchone()
            if row is None:
                raise LookupError("Budget entry not found in this club.")

            conn.execute("DELETE FROM BudgetEntry WHERE entryID = ?", (entry_id,))

        return {"deleted": True, "entryID": entry_id, "summary": BudgetEntry.getBalance(club_id)}

    # List all budget entries for a club
    @staticmethod
    def listByClub(club_id):
        conn = get_db_connection()
        try:
            _ensure_budget_columns(conn)
            rows = conn.execute(
                """
                SELECT b.*, s.fullName AS treasurerName
                FROM BudgetEntry b
                JOIN Student s ON s.studentID = b.treasurer_id
                WHERE b.club_id = ?
                ORDER BY b.entryID DESC
                """,
                (club_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # Derive club balance dynamically starting from 5000.00
    @staticmethod
    def getBalance(club_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN entryType IN ('ALLOCATION', 'INCOME') THEN amount ELSE 0 END), 0.0) AS addedAllocations,
                    COALESCE(SUM(CASE WHEN entryType = 'EXPENSE' THEN amount ELSE 0 END), 0.0) AS totalExpenses,
                    COUNT(*) AS entryCount
                FROM BudgetEntry
                WHERE club_id = ?
                """,
                (club_id,),
            ).fetchone()
            total_allocations = STARTING_CLUB_BUDGET + row["addedAllocations"]
            total_expenses = row["totalExpenses"]
            balance = total_allocations - total_expenses
            return {
                "totalAllocations": round(total_allocations, 2),
                "totalExpenses": round(total_expenses, 2),
                "budgetBalance": round(balance, 2),
                "entryCount": row["entryCount"],
            }
        finally:
            conn.close()
