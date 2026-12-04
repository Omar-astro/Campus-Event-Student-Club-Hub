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
