# ============================================================================
# Zewail Pulse — Background Scheduler Service Template (FR-08, FR-02)
# Reference: SDD Figure 3.1, Table 4.1 & Section 3.2
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-48] Background Job Runner for 24-Hour Event Reminders & Token Cleanup
# What needs to be built here:
# - Initialize APScheduler BackgroundScheduler on app startup (skipped in unit test mode).
# - Register periodic interval job (every SCHEDULER_INTERVAL_SECONDS, e.g. 60s) that enters the Controller layer
#   by calling EventController.sendDueReminders() per SDD Figure 3.1 & Table 4.1.
# - Register periodic cleanup job for expired PasswordResetToken records.
# - Ensure clean graceful shutdown on application exit.
