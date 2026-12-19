"""Announcement domain model delegating persistence to AnnouncementRepository (B1C-04)."""

from src.repositories.club_repository import AnnouncementRepository

_announcement_repo = AnnouncementRepository()


class Announcement:
    @staticmethod
    def publish(club_id, author_id, title, content, is_pinned=False):
        clean_title = (title or "").strip()
        clean_content = (content or "").strip()

        if not clean_title or len(clean_title) > 120:
            raise ValueError("Title is required and must be 120 characters or less.")
        if not clean_content:
            raise ValueError("Announcement content is required.")

        return _announcement_repo.create(
            club_id=club_id,
            author_id=author_id,
            title=clean_title,
            content=clean_content,
            is_pinned=is_pinned,
        )

    @staticmethod
    def pin(announcement_id, club_id, is_pinned=True):
        return _announcement_repo.toggle_pin(announcement_id, club_id, is_pinned=is_pinned)

    @staticmethod
    def listByClub(club_id, limit=50):
        return _announcement_repo.list_by_club(club_id, limit=limit)

    @staticmethod
    def delete(announcement_id, club_id):
        return _announcement_repo.delete(announcement_id, club_id)
