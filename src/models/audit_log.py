"""AuditLog model delegating SQLite persistence to AuditLogRepository (B1C-02)."""

from datetime import datetime, timezone

from src.repositories.identity_repository import AuditLogRepository

SUPPORTED_ACTION_TYPES = {
    "LOCKOUT",
    "PASSWORD_RESET",
    "MEMBER_OFFBOARDED",
    "LEADERSHIP_HANDOVER",
    "PROPOSAL_APPROVED",
    "PROPOSAL_REJECTED",
    "EVENT_CANCELLED",
    "OFFICIAL_EVENT_PUBLISHED",
    "CHARTER_APPROVED",
    "CHARTER_REVISION_REQUESTED",
    "CHARTER_REJECTED",
    "POST_HIDDEN",
    "ADMIN_CREATED",
    "ADMIN_DEACTIVATED",
    "EVENT_REMINDER_SENT",
}

_audit_repo = AuditLogRepository()


class AuditLog:
    def __init__(
        self,
        logID=None,
        user_id=None,
        actionType=None,
        targetEntity=None,
        details=None,
        ipAddress=None,
        timestamp=None,
    ):
        self.logID = logID
        self.user_id = user_id
        self.actionType = actionType
        self.targetEntity = targetEntity
        self.details = details
        self.ipAddress = ipAddress
        self.timestamp = timestamp

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(**dict(row))

    @classmethod
    def record(
        cls,
        user_id,
        action_type,
        target_entity,
        details=None,
        ip_address=None,
        conn=None,
    ):
        if action_type not in SUPPORTED_ACTION_TYPES:
            raise ValueError(f"Unsupported actionType: {action_type}")
        if not isinstance(target_entity, str) or not target_entity.strip() or len(target_entity.strip()) > 50:
            raise ValueError("target_entity must be a non-empty string of at most 50 characters.")
        clean_target = target_entity.strip()
        clean_ip = ip_address[:45] if isinstance(ip_address, str) else None
        timestamp = datetime.now(timezone.utc).isoformat()

        log_id = _audit_repo.insert_entry(
            user_id=user_id,
            action_type=action_type,
            target_entity=clean_target,
            details=details,
            ip_address=clean_ip,
            timestamp=timestamp,
            conn=conn,
        )

        return cls(
            logID=log_id,
            user_id=user_id,
            actionType=action_type,
            targetEntity=clean_target,
            details=details,
            ipAddress=clean_ip,
            timestamp=timestamp,
        )

    @staticmethod
    def listRecent(limit=100, action_type=None, target_entity=None):
        """Return recent AuditLog entries joined with actor User info for the Admin Console."""
        return _audit_repo.list_recent(
            limit=limit,
            action_type=action_type,
            target_entity=target_entity,
        )
