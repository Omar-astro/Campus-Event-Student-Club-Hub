"""
=========================================================================
[B1D-02] BONUS 1D (+0.5 Grade — Pattern 2 of 3): Adapter NotificationPort
Owner: Omar Ashraf (202400725) | Dedicated Branch: bonus/design-patterns
=========================================================================
What needs to be built here (Adapter Design Pattern):
- Target Interface `NotificationAdapter(ABC)`:
  - `send(to_email: str, subject: str, body: str) -> dict`
- Concrete Adapters:
  1. `SMTPNotificationAdapter(NotificationAdapter)`:
     - Wraps Python's `smtplib.SMTP` + `EmailMessage` + STARTTLS login/send behind `send()`.
  2. `MockNotificationAdapter(NotificationAdapter)`:
     - Records outbound notifications in an in-memory outbox list for automated pytest verification
       and offline development without touching external SMTP servers.
- Refactor `src/services/email_service.py` to depend on `NotificationAdapter` (injectable via
  `create_app(config_name)`), decoupling controllers/services from third-party SMTP mechanics.
- Architectural Justification & Trade-Offs (for Bonus Report & Oral Defense):
  - Benefit: Swapping SMTP for SendGrid/Mailtrap/Mock requires zero controller/service edits.
  - Trade-off: Adds an extra abstraction layer/class hierarchy for simple email sending.
=========================================================================
"""
