-- ============================================================================
-- Zewail Pulse — Phase 4 Database Schema Template (SQLite)
-- Reference: SDD Section 4.4.1 (ER Diagram) & Section 4.4.3 (Data Dictionary)
-- Note: Code removed — replace each numbered placeholder with SQLite DDL.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- [PH-01] Core Identity, Profile & Security Tables (User, Student, WebsiteAdmin, PasswordResetToken, AuditLog)
-- What needs to be built here:
-- - Enable SQLite foreign keys pragma (PRAGMA foreign_keys = ON;).
-- - Table User: userID (INTEGER PK AUTOINCREMENT), email (TEXT max 100 UNIQUE, @zewailcity.edu.eg check),
--   passwordHash (TEXT max 255), role (TEXT CHECK IN ('STUDENT', 'ADMIN')),
--   failedAttempts (INTEGER DEFAULT 0), lockedUntil (TEXT NULL), isVerified (INTEGER DEFAULT 1), createdAt (TEXT).
-- - Table Student: studentID (TEXT 9 chars PK, format 202XXXXXX), userID (INTEGER UNIQUE FK -> User.userID),
--   fullName (TEXT max 100), phoneNumber (TEXT max 15), major (TEXT max 50),
--   cohortYear (INTEGER CHECK 2020..2030), bio (TEXT max 500), profilePicture (TEXT max 255).
-- - Table WebsiteAdmin: adminID (INTEGER PK AUTOINCREMENT), userID (INTEGER UNIQUE FK -> User.userID),
--   adminStaffEmail (TEXT max 100 UNIQUE), departmentOffice (TEXT max 80),
--   permissionsLevel (TEXT CHECK IN ('SUPER_ADMIN', 'EVENT_MODERATOR')).
-- - Table PasswordResetToken: tokenID (INTEGER PK AUTOINCREMENT), user_id (INTEGER FK -> User.userID),
--   tokenHash (TEXT max 255 UNIQUE), expiresAt (TEXT), isUsed (INTEGER DEFAULT 0).
-- - Table AuditLog: logID (INTEGER PK AUTOINCREMENT), user_id (INTEGER FK -> User.userID),
--   actionType (TEXT max 50), targetEntity (TEXT max 50), details (TEXT), ipAddress (TEXT max 45), timestamp (TEXT).
CREATE TABLE IF NOT EXISTS User (
    userID INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE CHECK (length(email) <= 100 AND email GLOB '?*@zewailcity.edu.eg'),
    passwordHash TEXT NOT NULL CHECK(length(passwordHash) <= 255),
    role TEXT NOT NULL CHECK(role IN ('STUDENT', 'ADMIN')),
    failedAttempts INTEGER NOT NULL DEFAULT 0,
    lockedUntil TEXT NULL, --this is for storing the timestamp of the user
    isVerified INTEGER NOT NULL DEFAULT 1 CHECK(isVerified in (0, 1)),
    createdAt TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS Student (
    studentID TEXT PRIMARY KEY CHECK(studentID GLOB '202[0-9][0-9][0-9][0-9][0-9][0-9]'),
    userID INTEGER NOT NULL UNIQUE REFERENCES User(userID) ON DELETE CASCADE,
    fullName TEXT NOT NULL CHECK(length(fullName) <= 100),
    phoneNumber TEXT CHECK(length(phoneNumber) <= 15 OR phoneNumber IS NULL),
    major TEXT CHECK(length(major) <= 50 OR major IS NULL),
    cohortYear INTEGER CHECK (cohortYear IS NULL OR cohortYear BETWEEN 2010 AND 2030),
    bio TEXT CHECK (bio IS NULL OR length(bio) <= 500),
    profilePicture TEXT CHECK (profilePicture IS NULL OR length(profilePicture) <= 255)
);

CREATE TABLE IF NOT EXISTS WebsiteAdmin (
    adminID INTEGER PRIMARY KEY AUTOINCREMENT,
    userID INTEGER NOT NULL UNIQUE REFERENCES User(userID) ON DELETE CASCADE,
    adminStaffEmail TEXT NOT NULL UNIQUE CHECK(length(adminStaffEmail) <= 100),
    departmentOffice TEXT CHECK(length(departmentOffice) <= 80),
    permissionsLevel TEXT NOT NULL CHECK(permissionsLevel IN ('SUPER_ADMIN', 'EVENT_MODERATOR'))
);

CREATE TABLE IF NOT EXISTS PasswordResetToken (
    tokenID INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES User(userID) ON DELETE CASCADE,
    tokenHash TEXT NOT NULL UNIQUE CHECK(length(tokenHash) <= 255),
    expiresAt TEXT NOT NULL DEFAULT (datetime('now', '+1 hour')),
    isUsed INTEGER NOT NULL DEFAULT 0 CHECK(isUsed in (0, 1))
);

CREATE TABLE IF NOT EXISTS AuditLog (
    logID INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER REFERENCES User(userID) ON DELETE SET NULL,
    actionType TEXT NOT NULL CHECK(length(actionType) <= 50),
    targetEntity TEXT NOT NULL CHECK(length(targetEntity) <= 50),
    details TEXT,
    ipAddress TEXT CHECK (ipAddress IS NULL OR length(ipAddress) <= 45),
    timestamp TEXT NOT NULL DEFAULT (datetime('now'))
);

-- [PH-02] Club, Membership & Community Tables (Club, Membership, BudgetEntry, Announcement, QuestionAnswer, ClubCharterRequest)
-- What needs to be built here:
-- - Table Club: clubID (INTEGER PK AUTOINCREMENT), name (TEXT max 80 UNIQUE),
--   category (TEXT CHECK IN ('ENGINEERING', 'SCIENCE', 'ARTS', 'COMMUNITY')),
--   mission (TEXT), vision (TEXT), logo (TEXT max 255), bannerImage (TEXT max 255),
--   recruitmentStatus (TEXT CHECK IN ('OPEN', 'BY_APPLICATION', 'CLOSED') DEFAULT 'CLOSED'),
--   meetingSchedule (TEXT max 120), contactEmail (TEXT max 100), facultyAdvisorName (TEXT max 100).
--   (Note: budgetBalance is ALWAYS derived dynamically, never stored as a column.)
-- - Table Membership: membershipID (INTEGER PK AUTOINCREMENT), student_id (TEXT FK -> Student.studentID),
--   club_id (INTEGER FK -> Club.clubID), officerRoleTitle (TEXT max 50 NULL),
--   committeeAssigned (TEXT max 50 NULL), committeePreference (TEXT max 50), statement (TEXT),
--   status (TEXT CHECK IN ('PENDING', 'ACTIVE', 'REJECTED', 'INACTIVE')), joinDate (TEXT), reviewNote (TEXT NULL).
-- - Partial unique index on Membership(student_id, club_id) WHERE status = 'PENDING'
--   to enforce FR-10 duplicate pending application guard at the database level.
-- - Table BudgetEntry (schema ready for Phase 5): entryID, club_id FK, treasurer_id FK, entryType, amount > 0, description, entryDate.
-- - Table Announcement (schema ready for FR-04 badge query & Phase 5): announcementID, club_id FK, author_id FK, title, content, publishDate, isPinned.
-- - Table QuestionAnswer (schema ready for FR-04 badge query & Phase 5): qaID, club_id FK, student_id FK, officer_id FK NULL, questionText, answerText NULL, askedDate, answeredDate NULL, isResolved, isHidden.
-- - Table ClubCharterRequest (schema ready for Phase 5): charterID, founder_id FK, admin_id FK NULL, proposedClubName UNIQUE, category, mission, constitutionDocUrl, advisorName, advisorEmail, status, feedbackNotes, submittedAt.

-- [PH-03] Venue, Event, Registration & Bookmark Tables + Performance Indexes (Venue, Event, EventRegistration, Bookmark, EventProposal)
-- What needs to be built here:
-- - Table Venue: venueID (INTEGER PK AUTOINCREMENT), buildingName (TEXT max 60),
--   roomNumber (TEXT max 30), seatingCapacity (INTEGER CHECK > 0).
-- - Table Event: eventID (INTEGER PK AUTOINCREMENT), club_id (INTEGER FK -> Club.clubID NULL for official events),
--   venue_id (INTEGER FK -> Venue.venueID), title (TEXT max 120), description (TEXT),
--   category (TEXT max 40), majorFocus (TEXT max 50), eventDate (TEXT), startTime (TEXT), endTime (TEXT),
--   capacity (INTEGER CHECK > 0), posterImage (TEXT max 255),
--   approvalStatus (TEXT CHECK IN ('APPROVED', 'CANCELLED')).
--   (Note: registeredCount is ALWAYS derived via COUNT of active registrations, never stored.)
-- - Table EventRegistration: registrationID (INTEGER PK AUTOINCREMENT), student_id (TEXT FK -> Student.studentID),
--   event_id (INTEGER FK -> Event.eventID), registrationDate (TEXT),
--   status (TEXT CHECK IN ('REGISTERED', 'CANCELLED')),
--   attendanceStatus (TEXT CHECK IN ('PRESENT', 'ABSENT') DEFAULT 'ABSENT'),
--   ticketCode (TEXT max 32 UNIQUE), checkedInAt (TEXT NULL).
-- - Unique index/constraint on EventRegistration(student_id, event_id) WHERE status = 'REGISTERED' to prevent double booking.
-- - Table Bookmark: bookmarkID (INTEGER PK AUTOINCREMENT), student_id (TEXT FK -> Student.studentID),
--   event_id (INTEGER FK -> Event.eventID), reminderSent (INTEGER DEFAULT 0), createdAt (TEXT),
--   UNIQUE(student_id, event_id).
-- - Table EventProposal (schema ready for Phase 5): proposalID, club_id FK, venue_id FK, admin_id FK NULL, event_id FK NULL,
--   title, description, category, requestedDate, startTime, endTime, expectedAttendance, status, adminFeedback, submittedAt.
-- - Performance indexes (NFR-1): idx_event_date_cat_major, idx_reg_event_status, idx_membership_club_status, idx_bookmark_student.
