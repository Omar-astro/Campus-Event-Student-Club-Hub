"""Club domain model delegating persistence to ClubRepository (B1C-04)."""

import io
from PIL import Image, UnidentifiedImageError

from src.repositories.club_repository import ClubRepository

VALID_CATEGORIES = ("ENGINEERING", "SCIENCE", "ARTS", "COMMUNITY")
VALID_RECRUITMENT = ("OPEN", "BY_APPLICATION", "CLOSED")
MAX_BANNER_BYTES = 2 * 1024 * 1024  # 2 MB

_club_repo = ClubRepository()


class Club:

    @staticmethod
    def listClubs(category=None, search=None):
        return _club_repo.list_clubs(category=category, search=search)

    @staticmethod
    def getById(club_id):
        return _club_repo.get_by_id(club_id)

    @staticmethod
    def isAccepting(club_id):
        status = _club_repo.get_recruitment_status(club_id)
        if status in ("OPEN", "BY_APPLICATION"):
            return status
        return False

    @staticmethod
    def getActiveMembers(club_id):
        return _club_repo.get_active_members(club_id)

    @staticmethod
    def getOfficers(club_id):
        return _club_repo.get_officers(club_id)

    @staticmethod
    def getBudgetBalance(club_id):
        from src.models.budget_entry import BudgetEntry
        return BudgetEntry.getBalance(club_id)

    @staticmethod
    def updateShowcase(club_id, mission=None, vision=None, meeting_schedule=None, contact_email=None):
        clean_mission = (mission or "").strip()
        if not clean_mission:
            raise ValueError("Mission statement cannot be empty.")

        clean_vision = (vision or "").strip()
        clean_schedule = (meeting_schedule or "").strip()
        clean_email = (contact_email or "").strip()

        if len(clean_schedule) > 120:
            raise ValueError("Meeting schedule must be 120 characters or less.")
        if len(clean_email) > 100:
            raise ValueError("Contact email must be 100 characters or less.")

        return _club_repo.update_showcase(club_id, clean_mission, clean_vision, clean_schedule, clean_email)

    @staticmethod
    def setRecruitment(club_id, status):
        clean_status = (status or "").strip().upper()
        if clean_status not in VALID_RECRUITMENT:
            raise ValueError("recruitmentStatus must be OPEN, BY_APPLICATION, or CLOSED.")
        return _club_repo.set_recruitment(club_id, clean_status)

    @staticmethod
    def validateBanner(file_storage):
        if file_storage is None or not file_storage.filename:
            raise ValueError("Banner image file is required.")

        raw_bytes = file_storage.read()
        file_storage.seek(0)

        if not raw_bytes:
            raise ValueError("Uploaded file is empty.")
        if len(raw_bytes) > MAX_BANNER_BYTES:
            raise ValueError("Banner image must be smaller than 2 MB.")

        try:
            img = Image.open(io.BytesIO(raw_bytes))
            img.verify()
            fmt = (img.format or "").upper()
        except (UnidentifiedImageError, Exception):
            raise ValueError("Invalid image file. Only PNG and JPG are allowed.")

        if fmt not in ("PNG", "JPEG"):
            raise ValueError("Only PNG and JPG images are allowed.")

        return "png" if fmt == "PNG" else "jpg"

    @staticmethod
    def updateBanner(club_id, banner_path):
        return _club_repo.update_banner(club_id, banner_path)

    @staticmethod
    def rateClub(club_id, student_id, rating):
        """Enrolled non-officer member rates the club (1..5)."""
        try:
            val = int(rating)
        except (TypeError, ValueError):
            raise ValueError("Rating must be a number between 1 and 5.")
        if val < 1 or val > 5:
            raise ValueError("Rating must be between 1 and 5.")
        return _club_repo.rate_club(club_id, student_id, val)
