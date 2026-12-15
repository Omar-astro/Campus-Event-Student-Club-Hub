from datetime import datetime, timezone

from src.db import write_transaction

SUPPORTED_ACTION_TYPES = {
    "LOCKOUT",
    "PASSWORD_RESET",
    "MEMBER_OFFBOARDED",
    "LEADERSHIP_HANDOVER",
}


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

        sql = """
            INSERT INTO AuditLog (user_id, actionType, targetEntity, details, ipAddress, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        params = (user_id, action_type, clean_target, details, clean_ip, timestamp)

        if conn is not None:
            cursor = conn.execute(sql, params)
            log_id = cursor.lastrowid
        else:
            with write_transaction() as tx_conn:
                cursor = tx_conn.execute(sql, params)
                log_id = cursor.lastrowid

        return cls(
            logID=log_id,
            user_id=user_id,
            actionType=action_type,
            targetEntity=clean_target,
            details=details,
            ipAddress=clean_ip,
            timestamp=timestamp,
        )

# =========================================================================
# [P5-31] Phase 5 AuditLog Extensions (FR-17, FR-19, FR-20)
# Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
# What needs to be updated/added here:
# 1. Expand SUPPORTED_ACTION_TYPES to include Phase 5 governance events:
#    "PROPOSAL_APPROVED", "PROPOSAL_REJECTED", "EVENT_CANCELLED",
#    "OFFICIAL_EVENT_PUBLISHED", "CHARTER_APPROVED", "CHARTER_REVISION_REQUESTED",
#    "CHARTER_REJECTED", "POST_HIDDEN", "ADMIN_CREATED", "ADMIN_DEACTIVATED",
#    "EVENT_REMINDER_SENT".
# 2. Add AuditLog.listRecent(limit=100, action_type=None, target_entity=None) -> list[dict]:
#    - Queries immutable AuditLog joined with User.email ordered by timestamp DESC, logID DESC
#      for the Admin Governance Console Audit Log viewer (FR-20).
# =========================================================================

