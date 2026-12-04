# ============================================================================
# Zewail Pulse — Flask Application Entrypoint Template (Monolith MVC)
# Reference: SDD Figure 3.1 (Monolithic System Architecture) & Section 3.2
# Note: Code removed — replace placeholder comment with Flask app factory/runner.
# ============================================================================

# [PH-12] Flask App Initialization, Blueprint Registration, Error Handlers & Scheduler Boot
# What needs to be built here:
# - Initialize Flask application instance and apply Config (Development / Testing / Production).
# - Configure CORS for FRONTEND_ORIGIN with supports_credentials=True for session cookies.
# - Ensure UPLOAD_FOLDER (/uploads and /uploads/avatars) exists on startup and add safe file-serving route.
# - Register Phase 4 Controller Blueprints via src.controllers.register_blueprints(app):
#   AuthController (/api/auth), StudentController (/api/students), EventController (/api/events),
#   ClubController (/api/clubs), MembershipController (/api/clubs & /api/memberships).
# - Register global HTTP/500 error handlers returning styled JSON errors without exposing stack traces (NFR-4).
# - Add GET /api/health endpoint verifying DB connectivity (for NFR-4 recovery check).
# - Start background scheduler (unless running under pytest) and run Flask app in __main__.
