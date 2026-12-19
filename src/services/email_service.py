from flask import current_app, has_app_context

from src.config import get_config
from src.patterns.notification_adapter import (
    NotificationAdapter,
    build_notification_adapter,
)


class EmailService:
    _injected_adapter: NotificationAdapter | None = None

    @classmethod
    def set_adapter(cls, adapter: NotificationAdapter | None) -> None:
        """Inject or clear a custom NotificationAdapter instance."""
        cls._injected_adapter = adapter

    @classmethod
    def get_adapter(cls) -> NotificationAdapter:
        """Resolve adapter from explicit injection, app.extensions, or active config."""
        if cls._injected_adapter is not None:
            return cls._injected_adapter
        if has_app_context():
            ext_state = current_app.extensions.get("zewail_pulse") or {}
            app_adapter = ext_state.get("notification_adapter")
            if app_adapter is not None:
                return app_adapter
            return build_notification_adapter(current_app.config)
        return build_notification_adapter(get_config())

    @classmethod
    def send_email(cls, to_email, subject, body):
        adapter = cls.get_adapter()
        return adapter.send(to_email, subject, body)

    @classmethod
    def send_password_reset_email(cls, to_email, reset_url):
        subject = "Zewail Pulse — Password Reset Request"
        body = (
            "You requested a password reset for your Zewail Pulse account.\n\n"
            f"Reset link (valid for 1 hour, single-use): {reset_url}\n\n"
            "If you did not request this, you can safely ignore this email."
        )
        return cls.send_email(to_email, subject, body)

    @classmethod
    def send_event_reminder_email(cls, to_email, event_dict):
        title = event_dict.get("title", "Upcoming Event")
        date = event_dict.get("eventDate", "")
        time = event_dict.get("startTime", "")
        building = event_dict.get("buildingName", "")
        room = event_dict.get("roomNumber", "")
        venue = f"{building} {room}".strip() or "TBA"
        ticket_code = event_dict.get("ticketCode")

        subject = f"Zewail Pulse — Reminder: {title} is in 24 hours"
        lines = [
            f"Reminder for your registered event: {title}",
            f"Date: {date} at {time}".strip(),
            f"Venue: {venue}",
        ]
        if ticket_code:
            lines.append(f"Ticket Code: {ticket_code} (present this at check-in)")
        return cls.send_email(to_email, subject, "\n".join(lines))

    @classmethod
    def send_event_cancellation_email(cls, to_email, event_dict):
        title = event_dict.get("title", "Event")
        date = event_dict.get("eventDate", "")
        time = event_dict.get("startTime", "")
        subject = f"Zewail Pulse — Event Cancelled: {title}"
        body = (
            f"We regret to inform you that '{title}' scheduled for {date} {time} "
            "has been cancelled."
        )
        return cls.send_email(to_email, subject, body)

    @classmethod
    def send_membership_decision_email(cls, to_email, club_name, status, review_note=None):
        subject = f"Zewail Pulse — {club_name} Membership Update: {status}"
        lines = [
            f"Your membership application for {club_name} has been updated to: {status}.",
        ]
        if review_note:
            lines.append(f"Note from club officers: {review_note}")
        return cls.send_email(to_email, subject, "\n".join(lines))

    @classmethod
    def send_proposal_decision_email(cls, to_email, proposal_title, status, admin_feedback=None):
        subject = f"Zewail Pulse — Event Proposal {status}: {proposal_title}"
        lines = [
            f"Your event proposal '{proposal_title}' has been updated to: {status}.",
        ]
        if admin_feedback:
            lines.append(f"Administrator feedback: {admin_feedback}")
        return cls.send_email(to_email, subject, "\n".join(lines))

    @classmethod
    def send_charter_decision_email(cls, to_email, club_name, status, feedback_notes=None):
        subject = f"Zewail Pulse — Club Charter Update ({club_name}): {status}"
        lines = [
            f"Your club charter request for '{club_name}' has been updated to: {status}.",
        ]
        if feedback_notes:
            lines.append(f"Reviewer notes: {feedback_notes}")
        return cls.send_email(to_email, subject, "\n".join(lines))

    @classmethod
    def send_announcement_email(cls, to_email, club_name, title, content, is_pinned=False):
        pin_prefix = "[Pinned] " if is_pinned else ""
        subject = f"Zewail Pulse — {pin_prefix}{club_name}: {title}"
        body = f"[{club_name}] {title}\n\n{content}"
        return cls.send_email(to_email, subject, body)


send_password_reset_email = EmailService.send_password_reset_email
send_event_reminder_email = EmailService.send_event_reminder_email
send_event_cancellation_email = EmailService.send_event_cancellation_email
send_membership_decision_email = EmailService.send_membership_decision_email
send_proposal_decision_email = EmailService.send_proposal_decision_email
send_charter_decision_email = EmailService.send_charter_decision_email
send_announcement_email = EmailService.send_announcement_email

