"""
=========================================================================
[B1B-01] BONUS 1B (+1.0 Grade): Extension Registry for Application Factory
Owner: Omar Ashraf (202400725) | Dedicated Branch: bonus/blueprints-app-factory
=========================================================================
IMPORTANT: Develop and commit this ONLY on dedicated branch `bonus/blueprints-app-factory`!
(Skippable independently if Bonus 1B is not claimed.)

What needs to be built here (per CSAI 203 Bonus 1B — Application Factory Pattern):
1. Instantiate Flask extensions cleanly WITHOUT binding them to a global `app` instance:
   - `cors = CORS()` -> initialized inside `create_app(config_name)` via `cors.init_app(app, ...)`.
   - `scheduler_manager` / `db_manager` / `notification_adapter` attached cleanly to `app.extensions`
     (no module-level global mutable state leaking between Development, Testing, and Production apps!).
2. Support `create_app(config_name="development")` accepting:
   - String names: "development", "testing", "production" (resolved via CONFIG_MAP in src/config.py)
   - OR an explicit config class / dict override (for backward compatibility with tests).
3. Ensure multiple independent `create_app("testing")` calls create completely isolated test
   configurations & databases with zero cross-test state pollution.
4. Document the Application Factory design benefits & trade-offs in Bonus Report + Design v2.0 UML.
=========================================================================
"""
