from flask import Blueprint, jsonify, request, session
from src.controllers.auth_controller import require_student
from src.models.membership import (
    ClubNotFoundError,
    DuplicateMembershipError,
    Membership,
    RecruitmentClosedError,
)

membership_bp = Blueprint("memberships", __name__)
