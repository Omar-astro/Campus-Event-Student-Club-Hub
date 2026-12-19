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

# =========================================================================
# [P5-04b] Phase 5 Controller Blueprint Registry (All 10 SDD Controllers)
# Add to blueprint tuple once implemented:
# - ("src.controllers.content_controller", "content_bp")    [FR-13, FR-14]
# - ("src.controllers.budget_controller", "budget_bp")      [FR-13]
# - ("src.controllers.proposal_controller", "proposal_bp")  [FR-16]
# - ("src.controllers.charter_controller", "charter_bp")    [FR-18]
# - ("src.controllers.admin_controller", "admin_bp")        [FR-17, FR-19, FR-20]
#
# [B1A-01] BONUS 1A Slot (Dedicated Branch: bonus/blueprints-app-factory):
# - Register system_bp (health/uploads/index) and evolution_bp ([B2-03]) cleanly.
# =========================================================================

