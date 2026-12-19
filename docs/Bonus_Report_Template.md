<!-- =========================================================================
[B0-01] BONUS SUBMISSION ONLY — Standalone Bonus Report Template
Target Export Filename: CSAI203_BonusReport_Team17_202400725.pdf
Dedicated Moodle ZIP:   CSAI203_Bonus_Team17_202400725.zip
WARNING — SUBMISSION SEPARATION RULE (Course Project Spec p. 9):
Do NOT include this report, SRS v2, or Design v2 inside the Phase 5 Moodle ZIP!
Submit ONLY through the dedicated Moodle Bonus assignment link.
========================================================================= -->

# Zewail Pulse — CSAI 203 Bonus Report (Template)

> **Official Course Cover Page Required (Spec pp. 15–16):**
> Team 17 — Omar Ashraf (202400725), Abdelrahman Rabee (202400911), Ahmad Magdy (202400517)

## 1. Claimed Bonus Checklist (Update YES/NO before submission)

| Bonus Item | Max Grade | Claimed? | Dedicated GitHub Branch (Preserved) | Key Files / Evidence |
| :--- | :---: | :---: | :--- | :--- |
| **1A.** Flask Blueprints Modularization | 0.5 | _TBD_ | `bonus/blueprints-app-factory` | `src/controllers/*` |
| **1B.** Application Factory (`create_app(config_name)`) | 1.0 | _TBD_ | `bonus/blueprints-app-factory` | `src/app.py`, `src/extensions.py`, `src/config.py` |
| **1C.** Repository Pattern for Data Access | 1.0 | _TBD_ | `bonus/repository-pattern` | `src/repositories/*` |
| **1D.** Two+ Patterns (Singleton, Adapter, Strategy) | 0.5 | _TBD_ | `bonus/design-patterns` | `src/patterns/*` |
| **2.** Requirements Evolution (SRS v2 + Design v2 + 5 FRs + 4+ Tests) | 1.0 | _TBD_ | `bonus/req-evolution` | `CSAI203_SRS_v2_*`, `CSAI203_Design_v2_*`, `evolution_controller.py` |
| **3.** Flask `test_client()` Integration Suite & >= 80% Coverage | 1.0 | _TBD_ | `bonus/integration-coverage` | `tests/test_integration_e2e.py`, `.github/workflows/ci.yml` |
| **Total Claimed** | **5.0** | _TBD_ | All merged via PR & retained | |

## 2. Architectural Justification & Design Trade-Offs (Mandatory for Bonus 1A–1D)
- **2.1 Flask Blueprints (1A):** Domain-based blueprint split, benefits (modularity, independent team velocity, clean URL prefixes), trade-offs (blueprint registration boilerplate, cross-blueprint import discipline).
- **2.2 Application Factory `create_app(config_name)` (1B):** Eliminating global app coupling, clean Development/Testing/Production isolation, extension lazy init via `src/extensions.py`, trade-offs (requires Flask app context discipline).
- **2.3 Repository Pattern (1C):** Decoupling Controllers/Models from SQLite SQL via `src/repositories/`, benefits (testability with mock repos, single persistence boundary, swappable DB engine), trade-offs (extra mapping layer and indirection).
- **2.4 Singleton (`DatabaseManager`), Adapter (`NotificationAdapter`), Strategy (`VenueSlotStrategy` & `EventRecommendationStrategy`) (1D):** Why each pattern is justified in Zewail Pulse, how it works in code, and concrete design trade-offs.

## 3. Updated UML Diagrams (Mandatory for Bonus 1A–1D)
- Embed **Updated Detailed Class Diagram** showing Blueprints, `create_app`, `BaseRepository` + concrete Repositories, Singleton `DatabaseManager`, `NotificationAdapter`, and `Strategy` hierarchy.
- Embed **Updated / New Sequence Diagram(s)** tracing request flow through `View -> Blueprint Controller -> Model/Strategy -> Repository -> DatabaseManager Singleton -> SQLite` and `NotificationAdapter`.

## 4. CI/CD Coverage Evidence (Mandatory for Bonus 3)
- Paste screenshot of green GitHub Actions `pytest-cov` output proving **>= 80% coverage across `src/controllers` and `src/repositories`**.
- Summary table of coverage per controller and repository module.
