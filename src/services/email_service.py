# ============================================================================
# Zewail Pulse — Institutional SMTP Email Service Template (FR-02, FR-08, FR-11)
# Reference: SDD Figure 3.1, Figure 4.5 & SRS Section 3.5.3 / 3.5.4
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-21] SMTP STARTTLS Email Dispatcher (Reset Tokens, 24h Reminders, Decisions)
# What needs to be built here:
# - Configure SMTP client using Config (SMTP_HOST, SMTP_PORT=587, STARTTLS, SMTP_USER, SMTP_PASSWORD),
#   with a safe console/mock fallback mode in Development/Testing when SMTP credentials are absent.
# - send_password_reset_email(to_email, reset_url): send single-use 1-hour reset link (FR-02).
# - send_event_reminder_email(to_email, event_dict): send 24-hour reminder with venue, time, and ticket note (FR-08).
# - send_event_cancellation_email(to_email, event_dict): send emergency cancellation notice (FR-08).
# - send_membership_decision_email(to_email, club_name, status, review_note=None): send approval/rejection notice (FR-11).

import logging
import smtplib
from email.message import EmailMessage
from flask import current_app, has_app_context

from src.config import get_config

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    def _get_smtp_settings():
        if has_app_context():
            cfg = current_app.config
            return (
                cfg.get("SMTP_HOST", "smtp.gmail.com"),
                int(cfg.get("SMTP_PORT", 587)),
                bool(cfg.get("SMTP_USE_TLS", True)),
                cfg.get("SMTP_USER", ""),
                cfg.get("SMTP_PASSWORD", ""),
                bool(cfg.get("TESTING", False)),
            )
        cfg = get_config()
        return (
            cfg.SMTP_HOST,
            int(cfg.SMTP_PORT),
            bool(cfg.SMTP_USE_TLS),
            cfg.SMTP_USER,
            cfg.SMTP_PASSWORD,
            bool(getattr(cfg, "TESTING", False)),
        )

    @classmethod
    def send_email(cls, to_email, subject, body):
        host, port, use_tls, user, password, testing = cls._get_smtp_settings()

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = user or "noreply@zewailcity.edu.eg"
        msg["To"] = to_email
        msg.set_content(body)

        if testing or not host or not user or not password:
            logger.info("[Mock Email] To: %s | Subject: %s", to_email, subject)
            return {
                "status": "mocked",
                "to": to_email,
                "subject": subject,
                "body": body,
            }

        with smtplib.SMTP(host, port, timeout=10) as server:
            server.ehlo()
            if use_tls:
                server.starttls()
                server.ehlo()
            server.login(user, password)
            server.send_message(msg)

        return {
            "status": "sent",
            "to": to_email,
            "subject": subject,
        }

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


send_password_reset_email = EmailService.send_password_reset_email
send_event_reminder_email = EmailService.send_event_reminder_email
send_event_cancellation_email = EmailService.send_event_cancellation_email
send_membership_decision_email = EmailService.send_membership_decision_email
