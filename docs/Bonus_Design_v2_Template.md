<!-- =========================================================================
[B2-06b] BONUS 2 & BONUS 1 — Versioned Design Document v2.0 Supplement
Target Export Filename: CSAI203_Design_v2_Team17_202400725.pdf
Dedicated Branch: Bonus-Omar-work / main (consolidating Bonus 1A-1D + Bonus 2)
WARNING: Submit ONLY in the dedicated Bonus Moodle ZIP (NOT Phase 5 ZIP)!
========================================================================= -->

# Zewail Pulse — System Design Document v2.0 Supplement

> Extends the Phase 3 Design Document (`CSAI203_Design_Document_Team17.pdf`) with all
> refactored Flask architecture changes from **Bonus 1A–1D** and new features from
> **Bonus 2 (`FR-21..FR-25`)**, exported as `CSAI203_Design_v2_Team17_202400725.pdf`.

---

## 1. Refactored Flask Architecture (Bonus 1A–1D)
- **1A — Modular Flask Blueprints:** All routes split across 12 domain Blueprints (`auth_bp`, `student_bp`, `event_bp`, `club_bp`, `membership_bp`, `content_bp`, `budget_bp`, `proposal_bp`, `charter_bp`, `admin_bp`, `evolution_bp`, `system_bp`) registered in `src/controllers/__init__.py` with zero inline routes in `src/app.py`.
- **1B — Application Factory (`create_app(config_name)`):** `create_app("development"|"testing"|"production")` validates environments via `src/config.py`, builds isolated per-app test DBs (`build_isolated_testing_config()`), and binds lazy extensions (`cors`, `db_manager`, `notification_adapter`, `scheduler`) in `src/extensions.py` with zero global mutable state.
- **1C — Repository Layer (`src/repositories/`):** Strict layered separation (`View -> Controller Blueprint -> Model/Service -> Repository -> DatabaseManager -> SQLite`) across `BaseRepository` + `identity_repository.py`, `club_repository.py`, and `event_repository.py`.
- **1D — Design Patterns:**
  - **Singleton:** `DatabaseManager` managing connection PRAGMA policy & `BEGIN IMMEDIATE` transactions.
  - **Adapter:** `NotificationAdapter` (`SMTPNotificationAdapter` / `MockNotificationAdapter`) decoupled from `EmailService`.
  - **Strategy:** `EventRecommendationStrategy` (`MajorMatchStrategy`, `ClubAffinityStrategy`, `PopularityStrategy`) & `VenueSlotStrategy` (`EarliestOpenSlotStrategy`, `SameTimeNextDaysStrategy`).

---

## 2. Updated UML Diagrams (v2.0)

### 2.1 Updated Detailed Class Diagram (Figure 4.2 v2.0)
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
        +table_name* str
        +fetch_one(sql, params, conn) dict
        +fetch_all(sql, params, conn) list
        +execute(sql, params, conn) int
        +transaction() ContextManager
    }
    class IdentityRepositories {
        UserRepository
        StudentRepository
        WebsiteAdminRepository
        PasswordResetTokenRepository
        AuditLogRepository
    }
    class ClubRepositories {
        ClubRepository
        MembershipRepository
        AnnouncementRepository
        BudgetRepository
        QuestionAnswerRepository
        ClubCharterRepository
    }
    class EventRepositories {
        VenueRepository
        EventRepository
        EventRegistrationRepository
        EventWaitlistRepository
        BookmarkRepository
        EventProposalRepository
    }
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
    class VenueSlotStrategy {
        <<interface>>
        +suggest(venue_id, date, duration_mins, busy_slots)* list
    }
    class MajorMatchStrategy
    class ClubAffinityStrategy
    class PopularityStrategy
    class EarliestOpenSlotStrategy
    class SameTimeNextDaysStrategy

    ApplicationFactory --> Extensions
    Extensions --> DatabaseManager
    Extensions --> NotificationAdapter
    BaseRepository <|-- IdentityRepositories
    BaseRepository <|-- ClubRepositories
    BaseRepository <|-- EventRepositories
    BaseRepository --> DatabaseManager : injects
    NotificationAdapter <|.. SMTPNotificationAdapter
    NotificationAdapter <|.. MockNotificationAdapter
    EmailService --> NotificationAdapter : delegates
    EventRecommender o--> EventRecommendationStrategy
    EventRecommendationStrategy <|.. MajorMatchStrategy
    EventRecommendationStrategy <|.. ClubAffinityStrategy
    EventRecommendationStrategy <|.. PopularityStrategy
    VenueSlotStrategy <|.. EarliestOpenSlotStrategy
    VenueSlotStrategy <|.. SameTimeNextDaysStrategy
```

### 2.2 Sequence Diagram — Figure 4.9 (NEW): Atomic Waitlist Promotion (FR-21 + Repository + Singleton + Adapter)
```mermaid
sequenceDiagram
    actor Attendee
    participant UI as EventDetailsView
    participant Ctrl as EventController (event_bp)
    participant RegModel as EventRegistration
    participant WaitModel as EventWaitlist
    participant Repo as EventRegistrationRepo / EventWaitlistRepo
    participant DB as DatabaseManager (Singleton)
    participant Mail as NotificationAdapter (SMTP/Mock)

    Attendee->>UI: Click "Cancel Registration"
    UI->>Ctrl: DELETE /api/events/{id}/register
    Ctrl->>RegModel: cancel(studentID, eventID)
    RegModel->>DB: write_transaction() [BEGIN IMMEDIATE]
    RegModel->>Repo: mark registration CANCELLED
    RegModel->>WaitModel: promoteNextInLine(conn, eventID)
    WaitModel->>Repo: list_waiting(eventID, conn)
    Repo-->>WaitModel: earliest waiting student (#1 FIFO)
    WaitModel->>Repo: insert_promoted(studentID, eventID, ZP-code)
    WaitModel->>Repo: set_status(waitlistID, PROMOTED)
    DB-->>RegModel: COMMIT
    RegModel-->>Ctrl: {remainingSeats, promoted}
    Ctrl->>Mail: EmailService.get_adapter().send(email, ticketCode)
    Mail-->>Ctrl: {status: sent|mocked}
    Ctrl-->>UI: 200 OK {message, remainingSeats}
```

### 2.3 Sequence Diagram — Figure 4.10 (NEW): Strategy-Powered Event Recommendations (FR-25)
```mermaid
sequenceDiagram
    actor Student
    participant UI as DashboardView
    participant Ctrl as EvolutionController (evolution_bp)
    participant StRepo as StudentRepository
    participant EvRepo as EventRepository
    participant Ctx as EventRecommender
    participant Strat as MajorMatch / ClubAffinity / Popularity

    Student->>UI: Click strategy pill ("Trending")
    UI->>Ctrl: GET /api/events/recommendations?strategy=popularity&limit=4
    Ctrl->>Ctx: EventRecommender.from_name("popularity")
    Ctx-->>Ctrl: EventRecommender(PopularityStrategy)
    Ctrl->>StRepo: get_by_student_id & fetch_dashboard_aggregates
    StRepo-->>Ctrl: student profile + memberships
    Ctrl->>EvRepo: list_events()
    EvRepo-->>Ctrl: approved upcoming events
    Ctrl->>Ctx: recommend(student, events, memberships, limit=4)
    Ctx->>Strat: rank(student, events, memberships)
    Strat-->>Ctx: ranked list + recommendationReason
    Ctx-->>Ctrl: top 4 recommendations
    Ctrl-->>UI: 200 OK JSON {strategy, recommendations}
```

---

## 3. Updated ERD & Data Dictionary (v2.0)
Three additive evolution tables extend the 16 Phase 3/5 tables (total **19 tables**):
1. **`EventWaitlist`** (`deployment/schema_v2_evolution.sql`): `waitlistID (PK)`, `student_id (FK -> Student)`, `event_id (FK -> Event)`, `joinedAt`, `status IN ('WAITING','PROMOTED','CANCELLED')`, `promotedAt`, partial unique index `(student_id, event_id) WHERE status='WAITING'`, FIFO index `(event_id, status, joinedAt, waitlistID)`.
2. **`EventProposalRevision`** (`deployment/schema_v2_evolution.sql`): `revisionID (PK)`, `proposal_id (FK -> EventProposal)`, `revisionNo (>= 1)`, `previousStatus`, `previousSnapshot (JSON)`, `adminFeedbackAtTime`, `revisedAt`, `UNIQUE (proposal_id, revisionNo)`.
3. **`ClubRating`** (`deployment/schema.sql`): `ratingID (PK)`, `club_id (FK -> Club)`, `student_id (FK -> Student)`, `rating INTEGER CHECK (1..5)`, `UNIQUE (club_id, student_id)`.
