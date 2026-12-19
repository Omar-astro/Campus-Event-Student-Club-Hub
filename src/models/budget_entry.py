# BudgetEntry Domain Model (FR-13)
# Placeholder: P5-08

from datetime import date
from src.db import get_db_connection, write_transaction


class BudgetEntry:
    # Validate budget entry fields
    @staticmethod
    def validate(entry_type, amount, description, entry_date):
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

        clean_desc = (description or "").strip()
        if not clean_desc or len(clean_desc) > 200:
            raise ValueError("Description is required and must be 200 characters or less.")

        clean_date = (entry_date or "").strip()
        try:
            date.fromisoformat(clean_date)
        except ValueError:
            raise ValueError("entryDate must be a valid date in YYYY-MM-DD format.")

        return clean_type, round(num_amount, 2), clean_desc, clean_date

    # Add a new budget entry and return updated derived balance
    @staticmethod
    def add(club_id, treasurer_id, entry_type, amount, description, entry_date, override_warning=False):
        clean_type, num_amount, clean_desc, clean_date = BudgetEntry.validate(
            entry_type, amount, description, entry_date
        )

        current_summary = BudgetEntry.getBalance(club_id)
        budget_warning = False
        if clean_type == "EXPENSE" and num_amount > current_summary["budgetBalance"]:
            budget_warning = True

        with write_transaction() as conn:
            club = conn.execute("SELECT clubID FROM Club WHERE clubID = ?", (club_id,)).fetchone()
            if club is None:
                raise LookupError("Club not found.")

            cur = conn.execute(
                """
                INSERT INTO BudgetEntry (club_id, treasurer_id, entryType, amount, description, entryDate)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (club_id, treasurer_id, clean_type, num_amount, clean_desc, clean_date),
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

    # List all budget entries for a club
    @staticmethod
    def listByClub(club_id):
        conn = get_db_connection()
        try:
            rows = conn.execute(
                """
                SELECT b.*, s.fullName AS treasurerName
                FROM BudgetEntry b
                JOIN Student s ON s.studentID = b.treasurer_id
                WHERE b.club_id = ?
                ORDER BY b.entryDate DESC, b.entryID DESC
                """,
                (club_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    # Derive club balance dynamically (never stored in Club table)
    @staticmethod
    def getBalance(club_id):
        conn = get_db_connection()
        try:
            row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN entryType IN ('ALLOCATION', 'INCOME') THEN amount ELSE 0 END), 0.0) AS totalAllocations,
                    COALESCE(SUM(CASE WHEN entryType = 'EXPENSE' THEN amount ELSE 0 END), 0.0) AS totalExpenses,
                    COALESCE(SUM(CASE WHEN entryType IN ('ALLOCATION', 'INCOME') THEN amount ELSE -amount END), 0.0) AS budgetBalance,
                    COUNT(*) AS entryCount
                FROM BudgetEntry
                WHERE club_id = ?
                """,
                (club_id,),
            ).fetchone()
            return {
                "totalAllocations": round(row["totalAllocations"], 2),
                "totalExpenses": round(row["totalExpenses"], 2),
                "budgetBalance": round(row["budgetBalance"], 2),
                "entryCount": row["entryCount"],
            }
        finally:
            conn.close()
