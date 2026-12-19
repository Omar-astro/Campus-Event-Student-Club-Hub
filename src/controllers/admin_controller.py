"""
AdminController (/api/admin) — FR-17, FR-19, FR-20 Governance Console.

NOTE ABOUT FILE LENGTH / TEMPORARY FALLBACKS:
  Teammate models `EventProposal` ([P5-19] Abdelrahman), `ClubCharterRequest`
  ([P5-20] Abdelrahman), and `QuestionAnswer` ([P5-09] Ahmad) are still
  unimplemented placeholder files on `main`. Each route below checks `_load_model(...)`
  first and automatically delegates to those models once merged. Until then,
  inline SQL fallback blocks (marked `[TEMPORARY FALLBACK]`) keep every endpoint
  working end-to-end without editing teammates' files or causing merge conflicts.
  After Ahmad & Abdelrahman merge their branches, those fallback blocks can be deleted.
"""

from datetime import datetime, timezone
from importlib import import_module

from flask import Blueprint, jsonify, request, session

from src.controllers.auth_controller import require_admin
from src.db import get_db_connection, write_transaction
from src.models.audit_log import AuditLog
from src.models.event import Event, EventConflictError, EventDomainError, EventNotFoundError
from src.models.venue import Venue
from src.models.website_admin import WebsiteAdmin, WebsiteAdminError
from src.services.email_service import EmailService

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# =========================================================================
# SHARED HELPERS & LAZY TEAMMATE MODEL LOADER
# =========================================================================


class _ControllerError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def _load_model(module_path, class_name):
    """Lazily import teammate Phase 5 models so admin_bp loads even before merges."""
    try:
        module = import_module(module_path)
        return getattr(module, class_name, None)
    except ImportError:
        return None


def _current_admin():
    admin = WebsiteAdmin.getByUserId(session.get("userID"))
    if admin is None:
        raise _ControllerError("Active administrator profile not found.", 403)
    return admin


def _require_feedback(data, field_name, label):
    value = (data.get(field_name) or "").strip() if isinstance(data, dict) else ""
    if not value:
        raise _ControllerError(f"{label} is required.", 400)
    return value


def _error_response(exc, default_status=400):
    status = getattr(exc, "status_code", None)
    if status is None:
        is_not_found = isinstance(exc, LookupError) and not isinstance(exc, (KeyError, IndexError))
        status = 404 if is_not_found else default_status
    return jsonify({"error": str(exc)}), status


def _send_emails_safely(recipients, sender_fn):
    sent = 0
    for email in recipients:
        if email:
            try:
                sender_fn(email)
                sent += 1
            except Exception:
                continue
    return sent


def _club_officer_emails(club_id):
    conn = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT DISTINCT u.email
            FROM Membership m
            JOIN Student s ON s.studentID = m.student_id
            JOIN User u ON u.userID = s.userID
            WHERE m.club_id = ?
              AND m.status = 'ACTIVE'
              AND m.officerRoleTitle IS NOT NULL
              AND TRIM(m.officerRoleTitle) <> ''
            ORDER BY u.email ASC
            """,
            (club_id,),
        ).fetchall()
        return [r["email"] for r in rows]
    finally:
        conn.close()


def _charter_founder_email(charter_id):
    conn = get_db_connection()
    try:
        row = conn.execute(
            """
            SELECT u.email
            FROM ClubCharterRequest ccr
            JOIN Student s ON s.studentID = ccr.founder_id
            JOIN User u ON u.userID = s.userID
            WHERE ccr.charterID = ?
            """,
            (charter_id,),
        ).fetchone()
        return row["email"] if row else None
    finally:
        conn.close()


# =========================================================================
# FR-17 (Part 1/2): Event Proposal Review (List / Approve / Reject)
# Uses EventProposal [P5-19] when merged; [TEMPORARY FALLBACK] SQL otherwise.
# =========================================================================


@admin_bp.get("/proposals")
@require_admin
def list_proposals():
    status = (request.args.get("status") or "").strip().upper() or None
    model = _load_model("src.models.event_proposal", "EventProposal")
    if model is not None and hasattr(model, "listPending"):
        proposals = model.listPending(None if status == "ALL" else status)
        return jsonify({"proposals": proposals, "count": len(proposals)}), 200

    conn = get_db_connection()
    try:
        params = []
        where_sql = ""
        if status and status != "ALL":
            where_sql = "WHERE ep.status = ?"
            params.append(status)
        rows = conn.execute(
            f"""
            SELECT ep.*, c.name AS clubName, v.buildingName, v.roomNumber, v.seatingCapacity
            FROM EventProposal ep
            JOIN Club c ON c.clubID = ep.club_id
            JOIN Venue v ON v.venueID = ep.venue_id
            {where_sql}
            ORDER BY ep.submittedAt DESC, ep.proposalID DESC
            """,
            params,
        ).fetchall()
        proposals = [dict(r) for r in rows]
        return jsonify({"proposals": proposals, "count": len(proposals)}), 200
    finally:
        conn.close()


@admin_bp.post("/proposals/<int:proposal_id>/approve")
@require_admin
def approve_proposal(proposal_id):
    try:
        admin = _current_admin()
        model = _load_model("src.models.event_proposal", "EventProposal")
        if model is not None and hasattr(model, "approve"):
            result = model.approve(proposal_id, admin["adminID"], admin["userID"], request.remote_addr)
            proposal = result.get("proposal", result) if isinstance(result, dict) else result
            event = result.get("event") if isinstance(result, dict) else None
        else:
            proposal, event = _approve_proposal_tx(proposal_id, admin, request.remote_addr)

        officers = _club_officer_emails(proposal["club_id"]) if proposal.get("club_id") else []
        notified = _send_emails_safely(
            officers,
            lambda email: EmailService.send_proposal_decision_email(
                email, proposal["title"], "APPROVED"
            ),
        )
        return jsonify({"proposal": proposal, "event": event, "notifiedCount": notified}), 200
    except Exception as exc:
        return _error_response(exc)


# [TEMPORARY FALLBACK] Delete once EventProposal.approve() [P5-19] is merged.
def _approve_proposal_tx(proposal_id, admin, ip_address):
    with write_transaction() as conn:
        prop = conn.execute(
            "SELECT * FROM EventProposal WHERE proposalID = ?",
            (proposal_id,),
        ).fetchone()
        if prop is None:
            raise _ControllerError("Event proposal not found.", 404)
        if prop["status"] != "PENDING":
            raise _ControllerError("Proposal has already been processed.", 409)

        Venue.checkCapacity(prop["venue_id"], prop["expectedAttendance"])
        Event._ensure_venue_available(
            conn,
            prop["venue_id"],
            prop["requestedDate"],
            prop["startTime"],
            prop["endTime"],
            exclude_proposal_id=proposal_id,
        )
        new_event_id = Event.createFromProposal(conn, prop)

        conn.execute(
            "UPDATE EventProposal SET status = 'APPROVED', admin_id = ?, event_id = ? WHERE proposalID = ?",
            (admin["adminID"], new_event_id, proposal_id),
        )
        AuditLog.record(
            user_id=admin["userID"],
            action_type="PROPOSAL_APPROVED",
            target_entity=f"EventProposal:{proposal_id}",
            details=f"Approved proposal '{prop['title']}' -> Event:{new_event_id}",
            ip_address=ip_address,
            conn=conn,
        )
        updated_prop = dict(
            conn.execute("SELECT * FROM EventProposal WHERE proposalID = ?", (proposal_id,)).fetchone()
        )
        created_event = Event._row_to_dict(
            conn.execute(Event._base_query() + " WHERE e.eventID = ?", (new_event_id,)).fetchone()
        )
        return updated_prop, created_event


@admin_bp.post("/proposals/<int:proposal_id>/reject")
@require_admin
def reject_proposal(proposal_id):
    data = request.get_json(silent=True) or {}
    try:
        admin = _current_admin()
        feedback = _require_feedback(data, "adminFeedback", "adminFeedback")
        model = _load_model("src.models.event_proposal", "EventProposal")
        if model is not None and hasattr(model, "reject"):
            proposal = model.reject(
                proposal_id, admin["adminID"], admin["userID"], feedback, request.remote_addr
            )
        else:
            proposal = _reject_proposal_tx(proposal_id, admin, feedback, request.remote_addr)

        officers = _club_officer_emails(proposal["club_id"]) if proposal.get("club_id") else []
        notified = _send_emails_safely(
            officers,
            lambda email: EmailService.send_proposal_decision_email(
                email, proposal["title"], "REJECTED", admin_feedback=feedback
            ),
        )
        return jsonify({"proposal": proposal, "notifiedCount": notified}), 200
    except Exception as exc:
        return _error_response(exc)


# [TEMPORARY FALLBACK] Delete once EventProposal.reject() [P5-19] is merged.
def _reject_proposal_tx(proposal_id, admin, feedback, ip_address):
    with write_transaction() as conn:
        prop = conn.execute(
            "SELECT * FROM EventProposal WHERE proposalID = ?",
            (proposal_id,),
        ).fetchone()
        if prop is None:
            raise _ControllerError("Event proposal not found.", 404)
        if prop["status"] != "PENDING":
            raise _ControllerError("Proposal has already been processed.", 409)

        conn.execute(
            "UPDATE EventProposal SET status = 'REJECTED', admin_id = ?, adminFeedback = ? WHERE proposalID = ?",
            (admin["adminID"], feedback, proposal_id),
        )
        AuditLog.record(
            user_id=admin["userID"],
            action_type="PROPOSAL_REJECTED",
            target_entity=f"EventProposal:{proposal_id}",
            details=f"Rejected proposal '{prop['title']}': {feedback}",
            ip_address=ip_address,
            conn=conn,
        )
        return dict(
            conn.execute("SELECT * FROM EventProposal WHERE proposalID = ?", (proposal_id,)).fetchone()
        )


# =========================================================================
# FR-17 (Part 2/2): Emergency Event Cancellation & Attendee Notifications
# =========================================================================


@admin_bp.post("/events/<int:event_id>/cancel")
@require_admin
def cancel_event(event_id):
    data = request.get_json(silent=True) or {}
    reason = data.get("reason")
    try:
        admin = _current_admin()
        event_dict, recipients = Event.cancel(
            event_id=event_id,
            admin_user_id=admin["userID"],
            reason=reason,
            ip_address=request.remote_addr,
        )
        notified = _send_emails_safely(
            recipients,
            lambda email: EmailService.send_event_cancellation_email(email, event_dict),
        )
        return jsonify({"event": event_dict, "notifiedCount": notified}), 200
    except (EventNotFoundError, EventConflictError, EventDomainError, _ControllerError) as exc:
        return _error_response(exc)


# =========================================================================
# FR-19: Club Charter Review & Automated Activation
# Uses ClubCharterRequest [P5-20] when merged; [TEMPORARY FALLBACK] SQL otherwise.
# =========================================================================


@admin_bp.get("/charters")
@require_admin
def list_charters():
    status = (request.args.get("status") or "").strip().upper() or None
    model = _load_model("src.models.club_charter_request", "ClubCharterRequest")
    if model is not None and hasattr(model, "listAll"):
        charters = model.listAll(None if status == "ALL" else status)
        return jsonify({"charters": charters, "count": len(charters)}), 200

    conn = get_db_connection()
    try:
        params = []
        where_sql = ""
        if status and status != "ALL":
            where_sql = "WHERE ccr.status = ?"
            params.append(status)
        rows = conn.execute(
            f"""
            SELECT ccr.*, s.fullName AS founderName, s.major AS founderMajor, u.email AS founderEmail
            FROM ClubCharterRequest ccr
            JOIN Student s ON s.studentID = ccr.founder_id
            JOIN User u ON u.userID = s.userID
            {where_sql}
            ORDER BY ccr.submittedAt DESC, ccr.charterID DESC
            """,
            params,
        ).fetchall()
        charters = [dict(r) for r in rows]
        return jsonify({"charters": charters, "count": len(charters)}), 200
    finally:
        conn.close()


@admin_bp.post("/charters/<int:charter_id>/approve")
@require_admin
def approve_charter(charter_id):
    try:
        admin = _current_admin()
        model = _load_model("src.models.club_charter_request", "ClubCharterRequest")
        if model is not None and hasattr(model, "approve"):
            result = model.approve(charter_id, admin["adminID"], admin["userID"], request.remote_addr)
            charter = result["charter"]
            club = result["club"]
            membership = result.get("membership")
        else:
            charter, club, membership = _approve_charter_tx(charter_id, admin, request.remote_addr)

        founder_email = charter.get("founderEmail") or _charter_founder_email(charter_id)
        _send_emails_safely(
            [founder_email],
            lambda email: EmailService.send_charter_decision_email(
                email, charter["proposedClubName"], "APPROVED"
            ),
        )
        return jsonify({"charter": charter, "club": club, "membership": membership}), 200
    except Exception as exc:
        return _error_response(exc)


# [TEMPORARY FALLBACK] Delete once ClubCharterRequest.approve() [P5-20] is merged.
def _approve_charter_tx(charter_id, admin, ip_address):
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with write_transaction() as conn:
        charter = conn.execute(
            "SELECT * FROM ClubCharterRequest WHERE charterID = ?",
            (charter_id,),
        ).fetchone()
        if charter is None:
            raise _ControllerError("Charter request not found.", 404)
        if charter["status"] != "PENDING":
            raise _ControllerError("Charter request has already been processed.", 409)

        dup = conn.execute(
            "SELECT clubID FROM Club WHERE LOWER(name) = LOWER(?)",
            (charter["proposedClubName"],),
        ).fetchone()
        if dup is not None:
            raise _ControllerError("A club with that name already exists.", 409)

        club_cursor = conn.execute(
            """
            INSERT INTO Club (name, category, mission, recruitmentStatus, contactEmail, facultyAdvisorName)
            VALUES (?, ?, ?, 'CLOSED', ?, ?)
            """,
            (
                charter["proposedClubName"],
                charter["category"],
                charter["mission"],
                charter["advisorEmail"],
                charter["advisorName"],
            ),
        )
        new_club_id = club_cursor.lastrowid

        mem_cursor = conn.execute(
            """
            INSERT INTO Membership (
                student_id, club_id, officerRoleTitle, committeeAssigned, status, joinDate
            ) VALUES (?, ?, 'President', 'Executive Board', 'ACTIVE', ?)
            """,
            (charter["founder_id"], new_club_id, now_iso),
        )
        new_mem_id = mem_cursor.lastrowid

        conn.execute(
            "UPDATE ClubCharterRequest SET status = 'APPROVED', admin_id = ? WHERE charterID = ?",
            (admin["adminID"], charter_id),
        )
        AuditLog.record(
            user_id=admin["userID"],
            action_type="CHARTER_APPROVED",
            target_entity=f"Club:{new_club_id}",
            details=f"Approved charter '{charter['proposedClubName']}' for founder {charter['founder_id']}",
            ip_address=ip_address,
            conn=conn,
        )
        updated_charter = dict(
            conn.execute("SELECT * FROM ClubCharterRequest WHERE charterID = ?", (charter_id,)).fetchone()
        )
        new_club = dict(conn.execute("SELECT * FROM Club WHERE clubID = ?", (new_club_id,)).fetchone())
        new_mem = dict(conn.execute("SELECT * FROM Membership WHERE membershipID = ?", (new_mem_id,)).fetchone())
        return updated_charter, new_club, new_mem


def _handle_charter_feedback_decision(charter_id, target_status, action_type, model_method):
    data = request.get_json(silent=True) or {}
    try:
        admin = _current_admin()
        feedback = _require_feedback(data, "feedbackNotes", "feedbackNotes")
        model = _load_model("src.models.club_charter_request", "ClubCharterRequest")
        if model is not None and hasattr(model, model_method):
            charter = getattr(model, model_method)(
                charter_id, admin["adminID"], admin["userID"], feedback, request.remote_addr
            )
        else:
            with write_transaction() as conn:
                existing = conn.execute(
                    "SELECT * FROM ClubCharterRequest WHERE charterID = ?",
                    (charter_id,),
                ).fetchone()
                if existing is None:
                    raise _ControllerError("Charter request not found.", 404)
                if existing["status"] != "PENDING":
                    raise _ControllerError("Charter request has already been processed.", 409)

                conn.execute(
                    """
                    UPDATE ClubCharterRequest
                    SET status = ?, admin_id = ?, feedbackNotes = ?
                    WHERE charterID = ?
                    """,
                    (target_status, admin["adminID"], feedback, charter_id),
                )
                AuditLog.record(
                    user_id=admin["userID"],
                    action_type=action_type,
                    target_entity=f"ClubCharterRequest:{charter_id}",
                    details=f"{target_status} charter '{existing['proposedClubName']}': {feedback}",
                    ip_address=request.remote_addr,
                    conn=conn,
                )
                charter = dict(
                    conn.execute(
                        "SELECT * FROM ClubCharterRequest WHERE charterID = ?", (charter_id,)
                    ).fetchone()
                )

        founder_email = charter.get("founderEmail") or _charter_founder_email(charter_id)
        _send_emails_safely(
            [founder_email],
            lambda email: EmailService.send_charter_decision_email(
                email, charter["proposedClubName"], target_status, feedback_notes=feedback
            ),
        )
        return jsonify({"charter": charter}), 200
    except Exception as exc:
        return _error_response(exc)


@admin_bp.post("/charters/<int:charter_id>/revision")
@require_admin
def request_charter_revision(charter_id):
    return _handle_charter_feedback_decision(
        charter_id, "REVISION_REQUESTED", "CHARTER_REVISION_REQUESTED", "requestRevision"
    )


@admin_bp.post("/charters/<int:charter_id>/reject")
@require_admin
def reject_charter(charter_id):
    return _handle_charter_feedback_decision(
        charter_id, "REJECTED", "CHARTER_REJECTED", "reject"
    )


# =========================================================================
# FR-20 (Part 1/4): Official Campus Events (University Administration Host)
# =========================================================================


@admin_bp.get("/venues")
@require_admin
def list_admin_venues():
    venues = [v.to_dict() for v in Venue.listAll()]
    return jsonify({"venues": venues, "count": len(venues)}), 200


@admin_bp.post("/events/official")
@require_admin
def create_official_event():
    data = request.get_json(silent=True) or {}
    try:
        admin = _current_admin()
        try:
            venue_id = int(data.get("venue_id"))
            capacity = int(data.get("capacity"))
        except (TypeError, ValueError) as exc:
            raise _ControllerError("Valid integer venue_id and capacity are required.", 400) from exc

        event = Event.createOfficial(
            venue_id=venue_id,
            title=data.get("title"),
            description=data.get("description"),
            category=data.get("category"),
            major_focus=data.get("majorFocus"),
            event_date=data.get("eventDate"),
            start_time=data.get("startTime"),
            end_time=data.get("endTime"),
            capacity=capacity,
            admin_user_id=admin["userID"],
            ip_address=request.remote_addr,
        )
        return jsonify({"event": event}), 201
    except (EventNotFoundError, EventConflictError, EventDomainError, ValueError, _ControllerError) as exc:
        return _error_response(exc)


# =========================================================================
# FR-20 (Part 2/4): Q&A Content Moderation
# Uses QuestionAnswer [P5-09] when merged; [TEMPORARY FALLBACK] SQL otherwise.
# =========================================================================


@admin_bp.get("/qa")
@require_admin
def list_qa_for_moderation():
    include_hidden = (request.args.get("include_hidden", "true") or "true").strip().lower() in (
        "true",
        "1",
        "yes",
    )
    raw_club_id = request.args.get("club_id")
    club_id = None
    if raw_club_id not in (None, ""):
        try:
            club_id = int(raw_club_id)
        except ValueError:
            return jsonify({"error": "club_id must be an integer."}), 400

    model = _load_model("src.models.question_answer", "QuestionAnswer")
    if model is not None and hasattr(model, "listAllForModeration"):
        questions = model.listAllForModeration(include_hidden=include_hidden, club_id=club_id)
        return jsonify({"questions": questions, "count": len(questions)}), 200

    clauses = []
    params = []
    if not include_hidden:
        clauses.append("qa.isHidden = 0")
    if club_id is not None:
        clauses.append("qa.club_id = ?")
        params.append(club_id)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    conn = get_db_connection()
    try:
        rows = conn.execute(
            f"""
            SELECT
                qa.*,
                c.name AS clubName,
                asker.fullName AS askerName,
                officer.fullName AS officerName
            FROM QuestionAnswer qa
            JOIN Club c ON c.clubID = qa.club_id
            JOIN Student asker ON asker.studentID = qa.student_id
            LEFT JOIN Student officer ON officer.studentID = qa.officer_id
            {where_sql}
            ORDER BY qa.askedDate DESC, qa.qaID DESC
            """,
            params,
        ).fetchall()
        questions = [dict(r) for r in rows]
        return jsonify({"questions": questions, "count": len(questions)}), 200
    finally:
        conn.close()


@admin_bp.post("/qa/<int:qa_id>/hide")
@require_admin
def hide_qa_post(qa_id):
    data = request.get_json(silent=True) or {}
    try:
        admin = _current_admin()
        rationale = _require_feedback(data, "rationale", "rationale")
        model = _load_model("src.models.question_answer", "QuestionAnswer")
        if model is not None and hasattr(model, "hide"):
            question = model.hide(qa_id, admin["userID"], rationale, request.remote_addr)
        else:
            with write_transaction() as conn:
                existing = conn.execute(
                    "SELECT * FROM QuestionAnswer WHERE qaID = ?",
                    (qa_id,),
                ).fetchone()
                if existing is None:
                    raise _ControllerError("Q&A thread not found.", 404)
                conn.execute("UPDATE QuestionAnswer SET isHidden = 1 WHERE qaID = ?", (qa_id,))
                AuditLog.record(
                    user_id=admin["userID"],
                    action_type="POST_HIDDEN",
                    target_entity=f"QuestionAnswer:{qa_id}",
                    details=rationale,
                    ip_address=request.remote_addr,
                    conn=conn,
                )
                question = dict(
                    conn.execute("SELECT * FROM QuestionAnswer WHERE qaID = ?", (qa_id,)).fetchone()
                )
        return jsonify({"question": question}), 200
    except Exception as exc:
        return _error_response(exc)


# =========================================================================
# FR-20 (Part 3/4): Administrator Lifecycle & Minimum-1 Admin Guard
# =========================================================================


@admin_bp.get("/admins")
@require_admin
def list_admins():
    admins = WebsiteAdmin.listAll()
    return jsonify({"admins": admins, "count": len(admins)}), 200


@admin_bp.post("/admins")
@require_admin
def create_admin():
    data = request.get_json(silent=True) or {}
    try:
        acting = _current_admin()
        created = WebsiteAdmin.createAdmin(
            email=data.get("email"),
            password=data.get("password"),
            admin_staff_email=data.get("adminStaffEmail"),
            department_office=data.get("departmentOffice"),
            permissions_level=data.get("permissionsLevel"),
            acting_admin_user_id=acting["userID"],
            ip_address=request.remote_addr,
        )
        return jsonify({"admin": created}), 201
    except (WebsiteAdminError, _ControllerError) as exc:
        return _error_response(exc)


@admin_bp.delete("/admins/<int:admin_id>")
@require_admin
def deactivate_admin(admin_id):
    try:
        acting = _current_admin()
        deactivated = WebsiteAdmin.deactivate(
            target_admin_id=admin_id,
            acting_admin_user_id=acting["userID"],
            ip_address=request.remote_addr,
        )
        return jsonify({"admin": deactivated}), 200
    except (WebsiteAdminError, _ControllerError) as exc:
        return _error_response(exc)


# =========================================================================
# FR-20 (Part 4/4): Immutable Platform Audit Log Viewer
# =========================================================================


@admin_bp.get("/audit-logs")
@require_admin
def list_audit_logs():
    limit = request.args.get("limit", 100)
    action_type = request.args.get("actionType")
    target_entity = request.args.get("targetEntity")
    logs = AuditLog.listRecent(limit=limit, action_type=action_type, target_entity=target_entity)
    return jsonify({"logs": logs, "count": len(logs)}), 200
