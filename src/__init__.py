"""
Zewail Pulse — Backend Source Package

Strict MVC Architecture Layout:
- ``src/models/``: Domain classes and direct ``sqlite3`` persistence.
- ``src/controllers/``: Flask blueprints, RBAC decorators, and input validation.
- ``src/services/``: SMTP email dispatcher and background scheduler services.
- ``src/views/``: React SPA presentation layer.
"""

