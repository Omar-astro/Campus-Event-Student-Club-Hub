import importlib

_BLUEPRINTS = (
    ("src.controllers.auth_controller", "auth_bp"),
    ("src.controllers.student_controller", "student_bp"),
    ("src.controllers.event_controller", "event_bp"),
    ("src.controllers.club_controller", "club_bp"),
    ("src.controllers.membership_controller", "membership_bp"),
    ("src.controllers.content_controller", "content_bp"),
    ("src.controllers.budget_controller", "budget_bp"),
    ("src.controllers.proposal_controller", "proposal_bp"),
    ("src.controllers.charter_controller", "charter_bp"),
    ("src.controllers.admin_controller", "admin_bp"),
    ("src.controllers.system_controller", "system_bp"),
)


def register_blueprints(app):
    registered = []
    for module_path, attr_name in _BLUEPRINTS:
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

# =========================================================================
# [B1A-01] BONUS 1A Slot (Dedicated Branch: bonus/blueprints-app-factory):
# - Register system_bp (health/uploads/index) and evolution_bp ([B2-03]) cleanly.
# =========================================================================

