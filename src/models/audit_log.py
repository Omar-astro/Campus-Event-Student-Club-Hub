# ============================================================================
# Zewail Pulse — AuditLog Domain Model Template (FR-02, FR-12, NFR-2)
# Reference: SDD Figure 4.2 & Section 4.4.3 (Table: AuditLog)
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-17] Immutable Audit Log Writer
# What needs to be built here:
# - Define class AuditLog with attributes: logID, user_id, actionType, targetEntity,
#   details, ipAddress, timestamp.
# - record(user_id, action_type, target_entity, details, ip_address, conn=None):
#   insert an append-only row into AuditLog with UTC ISO timestamp.
# - Never log plaintext passwords or sensitive credentials in details (SRS Constraint 4).
# - Supported Phase 4 actionTypes: 'LOCKOUT', 'PASSWORD_RESET', 'MEMBER_OFFBOARDED', 'LEADERSHIP_HANDOVER'.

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
