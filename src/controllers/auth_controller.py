from functools import wraps
import re
import time
from flask import Blueprint, current_app, jsonify, request, session

from src.models.audit_log import AuditLog
from src.models.password_reset_token import PasswordResetToken
from src.models.student import Student
from src.models.user import User, UserDomainError
from src.services.email_service import EmailService

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

_STUDENT_ID_RE = re.compile(r"^202\d{6}$")
_IP_ATTEMPTS: dict[str, list[float]] = {}
_IP_WINDOW_SECONDS = 60.0
_IP_BURST_THRESHOLD = 5


def _apply_ip_backoff(ip_address):
    ip_key = ip_address or "unknown"
    now = time.monotonic()
    recent = [ts for ts in _IP_ATTEMPTS.get(ip_key, []) if now - ts < _IP_WINDOW_SECONDS]
    recent.append(now)
    _IP_ATTEMPTS[ip_key] = recent

    excess = len(recent) - _IP_BURST_THRESHOLD
    if excess > 0 and not current_app.config.get("TESTING"):
        time.sleep(min(0.5 * excess, 3.0))


def _set_authenticated_session(user, student=None):
    session.clear()
    session.permanent = True
    session["userID"] = user.userID
    session["role"] = user.role
    session["email"] = user.email
    if student is not None:
        session["studentID"] = student.studentID


def _serialize_user(user):
    return {
        "userID": user.userID,
        "email": user.email,
        "role": user.role,
        "isVerified": bool(user.isVerified),
    }


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    student_id = (data.get("studentID") or "").strip()
    full_name = (data.get("fullName") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    errors = {}
    if not student_id:
        errors["studentID"] = "Student ID is required."
    elif not _STUDENT_ID_RE.match(student_id):
        errors["studentID"] = "Student ID must be 9 digits starting with 202."

    if not full_name:
        errors["fullName"] = "Full name is required."

    if not email:
        errors["email"] = "Email is required."
    else:
        try:
            User.validate_email(email)
        except UserDomainError as exc:
            errors["email"] = str(exc)

    if not password:
        errors["password"] = "Password is required."
    else:
        try:
            User.validate_password_complexity(password)
        except UserDomainError as exc:
            errors["password"] = str(exc)

    if errors:
        return jsonify({"error": "Validation failed.", "errors": errors}), 400

    try:
        user = User.create_student_user(
            email=email,
            raw_password=password,
            studentID=student_id,
            fullName=full_name,
            phoneNumber=data.get("phoneNumber"),
            major=data.get("major"),
            cohortYear=data.get("cohortYear"),
            bio=data.get("bio"),
        )
        student = Student.getByUserId(user.userID)
    except UserDomainError as exc:
        msg = str(exc)
        lowered = msg.lower()
        if "already exists" in lowered or "duplicate" in lowered or "registered" in lowered:
            conflict_errors = {}
            if "email" in lowered:
                conflict_errors["email"] = msg
            if "student" in lowered:
                conflict_errors["studentID"] = msg
            return jsonify({"error": msg, "errors": conflict_errors}), 409
        return jsonify({"error": msg}), 400

    _set_authenticated_session(user, student)
    return jsonify({
        "message": "Account created and activated.",
        "user": _serialize_user(user),
        "student": student.to_dict(),
    }), 201


@auth_bp.post("/login")
def login():
    _apply_ip_backoff(request.remote_addr)

    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = User.findByEmail(email)
    if user is None:
        return jsonify({"error": "Invalid email or password."}), 401

    locked, remaining_seconds = user.isLocked()
    if locked:
        return jsonify({
            "error": "Account is temporarily locked due to too many failed login attempts.",
            "lockedUntil": user.lockedUntil,
            "retryAfterSeconds": remaining_seconds,
        }), 423

    if not user.verifyPassword(password):
        user.registerFailure(request.remote_addr)
        return jsonify({"error": "Invalid email or password."}), 401

    user.resetFailedAttempts()
    student = Student.getByUserId(user.userID) if user.role == "STUDENT" else None
    _set_authenticated_session(user, student)

    return jsonify({
        "message": "Login successful.",
        "role": user.role,
        "user": _serialize_user(user),
        "profile": student.to_dict() if student else None,
    }), 200


@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.get("/me")
def me():
    user_id = session.get("userID")
    if not user_id:
        return jsonify({"error": "Authentication required."}), 401
    user = User.findById(user_id)
    if user is None:
        session.clear()
        return jsonify({"error": "Authentication required."}), 401

    student = Student.getByUserId(user.userID) if user.role == "STUDENT" else None
    return jsonify({
        "user": _serialize_user(user),
        "student": student.to_dict() if student else None,
    }), 200


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("userID"):
            return jsonify({"error": "Authentication required."}), 401
        return fn(*args, **kwargs)

    return wrapper


def require_student(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("userID"):
            return jsonify({"error": "Authentication required."}), 401
        if session.get("role") != "STUDENT" or not session.get("studentID"):
            return jsonify({"error": "Student access required."}), 403
        return fn(*args, **kwargs)

    return wrapper


def _extract_club_id(kwargs):
    """Resolve target club_id from route kwargs, Flask view_args, or JSON body."""
    club_id = kwargs.get("club_id")
    if club_id is None and request.view_args:
        club_id = request.view_args.get("club_id")
    if club_id is None:
        payload = request.get_json(silent=True) or {}
        club_id = payload.get("club_id") or payload.get("clubID")
    return club_id


def _is_club_officer(student_id, club_id) -> bool:
    from src.models.membership import Membership

    return bool(Membership.isOfficer(student_id, club_id))


def _is_club_treasurer(student_id, club_id) -> bool:
    from src.models.membership import Membership

    member = Membership.getStudentClubMembership(student_id, club_id)
    if not member or member.get("status") != "ACTIVE":
        return False
    role_title = (member.get("officerRoleTitle") or "").strip().lower()
    return role_title == "treasurer"


def _club_role_guard(fn, *, role_check, unauth_role_msg, forbidden_msg):
    """Shared RBAC decorator enforcing active student club role membership."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("userID"):
            return jsonify({"error": "Authentication required."}), 401
        student_id = session.get("studentID")
        if session.get("role") != "STUDENT" or not student_id:
            return jsonify({"error": unauth_role_msg}), 403

        club_id = _extract_club_id(kwargs)
        authorized = False
        if club_id is not None:
            try:
                authorized = bool(role_check(student_id, club_id))
            except (ImportError, AttributeError):
                authorized = False

        if not authorized:
            return jsonify({"error": forbidden_msg}), 403
        return fn(*args, **kwargs)

    return wrapper


def require_club_officer(fn):
    return _club_role_guard(
        fn,
        role_check=_is_club_officer,
        unauth_role_msg="Club officer access required.",
        forbidden_msg="Club officer privileges required.",
    )


def require_club_treasurer(fn):
    """Restrict financial ledger mutations to the club's active Treasurer."""
    return _club_role_guard(
        fn,
        role_check=_is_club_treasurer,
        unauth_role_msg="Club treasurer access required.",
        forbidden_msg="Club treasurer privileges required.",
    )


def require_admin(fn):
    """Restrict /api/admin/* endpoints to active verified WebsiteAdmin accounts."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = session.get("userID")
        if not user_id:
            return jsonify({"error": "Authentication required."}), 401
        if session.get("role") != "ADMIN":
            return jsonify({"error": "Administrator access required."}), 403

        is_active_admin = False
        try:
            from src.models.website_admin import WebsiteAdmin

            admin = WebsiteAdmin.getByUserId(user_id)
            is_active_admin = admin is not None and bool(admin.get("isVerified", 1))
        except (ImportError, AttributeError):
            # Fallback against DB directly until [P5-29] WebsiteAdmin model exists
            from src.db import get_db_connection

            conn = get_db_connection()
            try:
                row = conn.execute(
                    """
                    SELECT wa.adminID
                    FROM WebsiteAdmin wa
                    JOIN User u ON u.userID = wa.userID
                    WHERE wa.userID = ? AND u.role = 'ADMIN' AND u.isVerified = 1
                    LIMIT 1
                    """,
                    (user_id,),
                ).fetchone()
                is_active_admin = row is not None
            finally:
                conn.close()

        if not is_active_admin:
            return jsonify({"error": "Administrator privileges required."}), 403
        return fn(*args, **kwargs)

    return wrapper


@auth_bp.post("/request-reset")
def request_reset():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not email:
        return jsonify({"error": "Email is required."}), 400

    user = User.findByEmail(email)
    if user is not None:
        raw_token = PasswordResetToken.create(user.userID)
        reset_url = f"{request.host_url.rstrip('/')}/login.html?reset_token={raw_token}"
        EmailService.send_password_reset_email(user.email, reset_url)

    return jsonify({
        "message": "If an account with that email exists, a password reset link has been sent."
    }), 200


@auth_bp.post("/reset-password")
def reset_password():
    data = request.get_json(silent=True) or {}
    raw_token = (data.get("token") or "").strip()
    new_password = data.get("newPassword") or data.get("password") or ""

    if not raw_token or not new_password:
        return jsonify({"error": "Reset token and new password are required."}), 400

    reset_token = PasswordResetToken.findByRawToken(raw_token)
    if reset_token is None or not reset_token.isValid():
        return jsonify({"error": "Invalid or expired password reset token."}), 400

    try:
        User.validate_password_complexity(new_password)
    except UserDomainError as exc:
        return jsonify({"error": str(exc)}), 400

    user = User.findById(reset_token.user_id)
    if user is None:
        return jsonify({"error": "Invalid or expired password reset token."}), 400

    reset_token.consume()
    user.updatePassword(new_password)
    session.clear()
    AuditLog.record(
        user.userID,
        "PASSWORD_RESET",
        f"user:{user.userID}",
        ip_address=request.remote_addr,
    )

    return jsonify({"message": "Password has been reset successfully."}), 200

