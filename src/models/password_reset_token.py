# ============================================================================
# Zewail Pulse — PasswordResetToken Model Template (FR-02)
# Reference: SDD Figure 4.2 & Section 4.4.3 (Table: PasswordResetToken)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-16] Single-Use Password Reset Token Generation & Consumption
# What needs to be built here:
# - Define class PasswordResetToken with attributes: tokenID, user_id, tokenHash, expiresAt, isUsed.
# - create(user_id): generate cryptographically secure random token (secrets.token_urlsafe),
#   store SHA-256 tokenHash in DB with expiresAt = now + 1 hour and isUsed = 0; return raw token for email link.
# - findByRawToken(raw_token): hash raw_token and query matching row.
# - isValid(): return True only if row exists, isUsed == 0, and current UTC time <= expiresAt.
# - consume(): inside write_transaction, mark isUsed = 1 and invalidate any other open tokens for user_id.
