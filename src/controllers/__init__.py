# ============================================================================
# Zewail Pulse — Controllers Package Marker & Blueprint Registry
# Reference: SDD Section 4.1.2 (Table 4.1) & Figure 4.2
# Note: Code removed — placeholder comments only.
# ============================================================================

# [PH-22] Phase 4 Flask Blueprint Registration Helper
# What needs to be built here:
# - Implement register_blueprints(app) to mount the 5 Phase 4 Controller Blueprints:
#   auth_bp, student_bp, event_bp, club_bp, membership_bp.
# - Enforce MVC boundary: Controllers handle HTTP request parsing, session/RBAC checks,
#   input validation, Model calls, email triggers, and HTTP status mapping; NO raw SQL here.
#   (Phase 5 will add content_bp, budget_bp, proposal_bp, charter_bp, admin_bp.)

import importlib

_PHASE4_BLUEPRINTS = (
    ("src.controllers.auth_controller", "auth_bp"),
    ("src.controllers.student_controller", "student_bp"),
    ("src.controllers.event_controller", "event_bp"),
    ("src.controllers.club_controller", "club_bp"),
    ("src.controllers.membership_controller", "membership_bp"),
)


def register_blueprints(app):
    """Register all available Phase 4 Flask controller blueprints onto ``app``."""
    registered = []
    for module_path, attr_name in _PHASE4_BLUEPRINTS:
        try:
            module = importlib.import_module(module_path)
        except ImportError:
            continue
        blueprint = getattr(module, attr_name, None)
        if blueprint is not None:
            app.register_blueprint(blueprint)
            registered.append(blueprint.name)
    return registered


__all__ = ["register_blueprints"]
