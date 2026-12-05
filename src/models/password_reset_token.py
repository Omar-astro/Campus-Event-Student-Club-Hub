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

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from src.db import get_db_connection, write_transaction


class PasswordResetToken:
    def __init__(
        self,
        tokenID=None,
        user_id=None,
        tokenHash=None,
        expiresAt=None,
        isUsed=0,
    ):
        self.tokenID = tokenID
        self.user_id = user_id
        self.tokenHash = tokenHash
        self.expiresAt = expiresAt
        self.isUsed = isUsed

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(**dict(row))

    @staticmethod
    def _hash_token(raw_token):
        return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

    @classmethod
    def create(cls, user_id):
        raw_token = secrets.token_urlsafe(32)
        token_hash = cls._hash_token(raw_token)
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()

        with write_transaction() as conn:
            conn.execute(
                """
                INSERT INTO PasswordResetToken (user_id, tokenHash, expiresAt, isUsed)
                VALUES (?, ?, ?, 0)
                """,
                (user_id, token_hash, expires_at),
            )

        return raw_token

    @classmethod
    def findByRawToken(cls, raw_token):
        if not isinstance(raw_token, str) or not raw_token.strip():
            return None
        token_hash = cls._hash_token(raw_token.strip())
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT * FROM PasswordResetToken WHERE tokenHash = ?",
                (token_hash,),
            ).fetchone()
            return cls.from_row(row)
        finally:
            conn.close()

    def isValid(self):
        if self.isUsed != 0 or not self.expiresAt:
            return False
        expires_dt = datetime.fromisoformat(str(self.expiresAt).replace("Z", "+00:00"))
        if expires_dt.tzinfo is None:
            expires_dt = expires_dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) <= expires_dt

    def consume(self):
        self.isUsed = 1
        with write_transaction() as conn:
            conn.execute(
                """
                UPDATE PasswordResetToken
                SET isUsed = 1
                WHERE tokenID = ? OR (user_id = ? AND isUsed = 0)
                """,
                (self.tokenID, self.user_id),
            )
