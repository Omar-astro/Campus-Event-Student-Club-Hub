"""BudgetEntry domain model delegating persistence to BudgetRepository (B1C-04)."""

from datetime import date

from src.repositories.club_repository import BudgetRepository, STARTING_CLUB_BUDGET

_budget_repo = BudgetRepository()


class BudgetEntry:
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

    @staticmethod
    def add(
        club_id,
        treasurer_id,
        entry_type,
        amount,
        description=None,
        entry_date=None,
        allocation=None,
        note=None,
        override_warning=False,
    ):
        alloc_val = allocation if allocation is not None else description
        clean_type, num_amount, clean_alloc, clean_note, clean_date = BudgetEntry.validate(
            entry_type, amount, alloc_val, note, entry_date
        )

        current_summary = BudgetEntry.getBalance(club_id)
        budget_warning = clean_type == "EXPENSE" and num_amount > current_summary["budgetBalance"]

        entry = _budget_repo.insert_entry(
            club_id=club_id,
            treasurer_id=treasurer_id,
            entry_type=clean_type,
            amount=num_amount,
            allocation=clean_alloc,
            note=clean_note,
            entry_date=clean_date,
        )
        updated_summary = BudgetEntry.getBalance(club_id)
        return {
            "entry": entry,
            "summary": updated_summary,
            "budgetWarning": budget_warning,
        }

    @staticmethod
    def delete(entry_id, club_id):
        _budget_repo.delete_entry(entry_id, club_id)
        return {"deleted": True, "entryID": entry_id, "summary": BudgetEntry.getBalance(club_id)}

    @staticmethod
    def listByClub(club_id):
        return _budget_repo.list_by_club(club_id)

    @staticmethod
    def getBalance(club_id):
        return _budget_repo.compute_derived_summary(club_id)
