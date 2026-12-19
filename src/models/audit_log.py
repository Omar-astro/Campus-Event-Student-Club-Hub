from datetime import datetime, timezone

from src.db import get_db_connection, write_transaction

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

    @staticmethod
    def listRecent(limit=100, action_type=None, target_entity=None):
        """Return recent AuditLog entries joined with actor User info for the Admin Console."""
        try:
            safe_limit = max(1, min(int(limit), 500))
        except (TypeError, ValueError):
            safe_limit = 100

        clauses = []
        params = []
        if isinstance(action_type, str) and action_type.strip():
            clauses.append("a.actionType = ?")
            params.append(action_type.strip())
        if isinstance(target_entity, str) and target_entity.strip():
            clauses.append("a.targetEntity = ?")
            params.append(target_entity.strip())

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(safe_limit)

        conn = get_db_connection()
        try:
            rows = conn.execute(
                f"""
                SELECT
                    a.logID,
                    a.user_id,
                    u.email AS actorEmail,
                    u.role AS actorRole,
                    a.actionType,
                    a.targetEntity,
                    a.details,
                    a.ipAddress,
                    a.timestamp
                FROM AuditLog a
                LEFT JOIN User u ON u.userID = a.user_id
                {where_sql}
                ORDER BY a.timestamp DESC, a.logID DESC
                LIMIT ?
                """,
                params,
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

