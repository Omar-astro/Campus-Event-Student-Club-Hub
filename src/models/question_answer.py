"""QuestionAnswer domain model delegating persistence to QuestionAnswerRepository (B1C-04)."""

from src.repositories.club_repository import QuestionAnswerRepository

_qa_repo = QuestionAnswerRepository()


class QuestionAnswer:
    @staticmethod
    def ask(club_id, student_id, question_text):
        clean_q = (question_text or "").strip()
        if not clean_q or len(clean_q) > 1000:
            raise ValueError("Question text is required and must be 1000 characters or less.")
        return _qa_repo.insert_question(club_id, student_id, clean_q)

    @staticmethod
    def answer(qa_id, club_id, officer_id, answer_text):
        clean_ans = (answer_text or "").strip()
        if not clean_ans:
            raise ValueError("Answer text is required.")
        return _qa_repo.record_answer(qa_id, club_id, officer_id, clean_ans)

    @staticmethod
    def resolve(qa_id, club_id, is_resolved=True):
        return _qa_repo.set_resolved(qa_id, club_id, is_resolved=is_resolved)

    @staticmethod
    def hide(qa_id, admin_user_id, rationale, ip_address=None):
        clean_reason = (rationale or "").strip() or "Hidden by administrator."
        return _qa_repo.hide_post(qa_id, admin_user_id, clean_reason, ip_address=ip_address)

    @staticmethod
    def listByClub(club_id, include_hidden=False, resolved_filter=None):
        return _qa_repo.list_by_club(
            club_id,
            include_hidden=include_hidden,
            resolved_filter=resolved_filter,
        )

    @staticmethod
    def listAllForModeration(include_hidden=True, club_id=None):
        return _qa_repo.list_all_for_moderation(
            include_hidden=include_hidden,
            club_id=club_id,
        )
