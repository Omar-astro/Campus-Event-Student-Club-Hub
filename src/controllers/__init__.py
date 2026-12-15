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
