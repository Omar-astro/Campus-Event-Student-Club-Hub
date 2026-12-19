"""PasswordResetToken model delegating persistence to PasswordResetTokenRepository (B1C-02)."""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from src.repositories.identity_repository import PasswordResetTokenRepository

_token_repo = PasswordResetTokenRepository()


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
        _token_repo.create_token(user_id=user_id, token_hash=token_hash, expires_at=expires_at)
        return raw_token

    @classmethod
    def findByRawToken(cls, raw_token):
        if not isinstance(raw_token, str) or not raw_token.strip():
            return None
        token_hash = cls._hash_token(raw_token.strip())
        return cls.from_row(_token_repo.find_by_hash(token_hash))

    def isValid(self):
        if self.isUsed != 0 or not self.expiresAt:
            return False
        expires_dt = datetime.fromisoformat(str(self.expiresAt).replace("Z", "+00:00"))
        if expires_dt.tzinfo is None:
            expires_dt = expires_dt.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) <= expires_dt

    def consume(self):
        self.isUsed = 1
        _token_repo.mark_used(self.tokenID, self.user_id)

    @classmethod
    def deleteExpired(cls):
        return _token_repo.purge_expired()
