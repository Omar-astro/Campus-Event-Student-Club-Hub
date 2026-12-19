<!-- =========================================================================
[B2-06b] BONUS 2 & BONUS 1 — Versioned Design Document v2.0 Supplement
Target Export Filename: CSAI203_Design_v2_Team17_202400725.pdf
Dedicated Branch: bonus/req-evolution (consolidating Bonus 1A-1D + Bonus 2)
WARNING: Submit ONLY in the dedicated Bonus Moodle ZIP (NOT Phase 5 ZIP)!
========================================================================= -->

# Zewail Pulse — System Design Document v2.0 Supplement

> Update the Phase 3 Design Document (`CSAI203_Design_Document_Team17.pdf`) with all
> refactored Flask architecture changes from **Bonus 1A–1D** and new features from
> **Bonus 2 (FR-21..FR-25)**, highlight all changes, and export as
> `CSAI203_Design_v2_Team17_202400725.pdf`.

## 1. Refactored Flask Architecture (Bonus 1A–1D)
- **1A — Modular Flask Blueprints:** All routes split across domain Blueprints (`auth_bp`, `student_bp`, `event_bp`, `club_bp`, `membership_bp`, `content_bp`, `budget_bp`, `proposal_bp`, `charter_bp`, `admin_bp`, `evolution_bp`, `system_bp`) with zero inline routes in `app.py`.
- **1B — Application Factory (`create_app(config_name)`):** Show `create_app("development"|"testing"|"production")` wiring `src/config.py`, `src/extensions.py`, Blueprints, Repositories, and Error Handlers without global state.
- **1C — Repository Layer (`src/repositories/`):** Show MVC + Repository separation (`View -> Controller Blueprint -> Model/Service -> Repository -> DatabaseManager -> SQLite`).
- **1D — Design Patterns:**
  - **Singleton:** `DatabaseManager` managing connection lifecycle & `BEGIN IMMEDIATE` transactions.
  - **Adapter:** `NotificationAdapter` (`SMTPNotificationAdapter` / `MockNotificationAdapter`) decoupled from `EmailService`.
  - **Strategy:** `EventRecommendationStrategy` (`MajorMatchStrategy`, `ClubAffinityStrategy`, `PopularityStrategy`) & `VenueSlotStrategy`.

## 2. Updated UML Diagrams Required (Draw.io -> Embed in Design v2.0 & Bonus Report)
1. **Updated Detailed Class Diagram (Figure 4.2 v2.0):**
   - Add `ApplicationFactory (create_app)` & `Extensions` (`cors`, `db_manager`, `notification_adapter`, `scheduler`).
   - Add `BaseRepository` + concrete Repositories (`UserRepository`, `StudentRepository`, `WebsiteAdminRepository`, `PasswordResetTokenRepository`, `AuditLogRepository`, `EventRepository`, `ClubRepository`).
   - Add `DatabaseManager <<Singleton>>`, `NotificationAdapter <<Adapter>>` (`SMTPNotificationAdapter`, `MockNotificationAdapter`), `EventRecommendationStrategy <<Strategy>>` (`MajorMatchStrategy`, `ClubAffinityStrategy`, `PopularityStrategy`), `EventRecommender`.
   - Add Bonus 2 entities (`EventWaitlist`, `EventFeedback`, `EvolutionController`).

```mermaid
classDiagram
    class ApplicationFactory {
        +create_app(config_name) Flask
    }
    class Extensions {
        +cors: CORS
        +init_extensions(app, config_name) dict
        +init_scheduler_extension(app)
    }
    class DatabaseManager {
        <<Singleton>>
        -_instance: DatabaseManager
        -_lock: Lock
        +get_instance()$ DatabaseManager
        +get_connection(db_path) Connection
        +write_transaction(db_path) ContextManager
    }
    class BaseRepository {
        <<abstract>>
        #db_manager: DatabaseManager
        +fetch_one(sql, params, conn) dict
        +fetch_all(sql, params, conn) list
        +execute(sql, params, conn) int
        +transaction() ContextManager
    }
    class UserRepository
    class StudentRepository
    class WebsiteAdminRepository
    class AuditLogRepository
    class NotificationAdapter {
        <<interface>>
        +send(to_email, subject, body)* dict
    }
    class SMTPNotificationAdapter
    class MockNotificationAdapter
    class EmailService {
        +set_adapter(adapter)
        +get_adapter() NotificationAdapter
        +send_email(to_email, subject, body) dict
    }
    class EventRecommender {
        -strategy: EventRecommendationStrategy
        +from_name(name)$ EventRecommender
        +recommend(student, events, memberships, limit) list
    }
    class EventRecommendationStrategy {
        <<interface>>
        +rank(student, events, memberships)* list
    }
    class MajorMatchStrategy
    class ClubAffinityStrategy
    class PopularityStrategy

    ApplicationFactory --> Extensions
    Extensions --> DatabaseManager
    Extensions --> NotificationAdapter
    BaseRepository <|-- UserRepository
    BaseRepository <|-- StudentRepository
    BaseRepository <|-- WebsiteAdminRepository
    BaseRepository <|-- AuditLogRepository
    BaseRepository --> DatabaseManager : injects
    NotificationAdapter <|.. SMTPNotificationAdapter
    NotificationAdapter <|.. MockNotificationAdapter
    EmailService --> NotificationAdapter : delegates
    EventRecommender o--> EventRecommendationStrategy
    EventRecommendationStrategy <|.. MajorMatchStrategy
    EventRecommendationStrategy <|.. ClubAffinityStrategy
    EventRecommendationStrategy <|.. PopularityStrategy
```

2. **New Sequence Diagram(s) (At least 1 required; recommended 2):**
   - **Figure 4.9 (NEW):** *Event Withdrawal & Atomic Waitlist Auto-Promotion (FR-21 + Repository + Singleton + Adapter)* — traces `EventDetailView -> EventController -> EventRegistrationRepository -> EventWaitlistRepository -> DatabaseManager (BEGIN IMMEDIATE) -> NotificationAdapter (SMTP/Mock)`.

```mermaid
sequenceDiagram
    actor Student
    participant UI as DashboardView
    participant Ctrl as EvolutionController
    participant StModel as Student / StudentRepository
    participant EvModel as Event
    participant Ctx as EventRecommender
    participant Strat as MajorMatchStrategy / ClubAffinityStrategy / PopularityStrategy

    Student->>UI: Select strategy tab ("By My Clubs")
    UI->>Ctrl: GET /api/events/recommendations?strategy=club
    Ctrl->>Ctx: EventRecommender.from_name("club")
    Ctx-->>Ctrl: EventRecommender(ClubAffinityStrategy)
    Ctrl->>StModel: getByStudentId(studentID) & getDashboardData(studentID)
    StModel-->>Ctrl: student profile + club memberships
    Ctrl->>EvModel: listEvents()
    EvModel-->>Ctrl: approved upcoming events
    Ctrl->>Ctx: recommend(student, events, memberships, limit=4)
    Ctx->>Strat: rank(student, events, memberships)
    Strat-->>Ctx: sorted event list with recommendationReason
    Ctx-->>Ctrl: top recommendations
    Ctrl-->>UI: 200 OK JSON {strategy, recommendations}
```

   - **Figure 4.10 (NEW):** *Strategy-Powered Personalized Event Recommendations (FR-25 + Blueprint + Strategy + Repository)* — see Mermaid diagram above (`DashboardView -> EvolutionController -> EventRecommender -> Strategy -> StudentRepository`).

## 3. Updated ERD & Data Dictionary (v2.0)
- Add `EventWaitlist`, `EventFeedback`, `BudgetEntry.spendingCategory`, and `Club.budgetAlertThreshold` to Figure 4.14 and Section 4.4.3.
