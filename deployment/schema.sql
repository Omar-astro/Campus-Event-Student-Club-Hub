-- ============================================================================
-- Zewail Pulse — Phase 4 Database Schema (Track C: PH-02)
-- Reference: SDD Section 4.4.1 (ER Diagram) & Section 4.4.3 (Data Dictionary)
-- ============================================================================

-- [PH-02] Club, Membership & Community Tables
CREATE TABLE IF NOT EXISTS Club (
    clubID INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE CHECK (length(name) <= 80),
    category TEXT NOT NULL CHECK (category IN ('ENGINEERING', 'SCIENCE', 'ARTS', 'COMMUNITY')),
    mission TEXT NOT NULL,
    vision TEXT NOT NULL DEFAULT '',
    logo TEXT DEFAULT '',
    bannerImage TEXT DEFAULT '',
    recruitmentStatus TEXT NOT NULL DEFAULT 'CLOSED'
        CHECK (recruitmentStatus IN ('OPEN', 'BY_APPLICATION', 'CLOSED')),
    meetingSchedule TEXT DEFAULT '',
    contactEmail TEXT DEFAULT '',
    facultyAdvisorName TEXT DEFAULT ''
    -- Note: budgetBalance is ALWAYS derived dynamically, never stored as a column.
);

CREATE TABLE IF NOT EXISTS Membership (
    membershipID INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    club_id INTEGER NOT NULL,
    officerRoleTitle TEXT DEFAULT NULL CHECK (officerRoleTitle IS NULL OR length(officerRoleTitle) <= 50),
    committeeAssigned TEXT DEFAULT NULL CHECK (committeeAssigned IS NULL OR length(committeeAssigned) <= 50),
    committeePreference TEXT NOT NULL DEFAULT '' CHECK (length(committeePreference) <= 50),
    statement TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'ACTIVE', 'REJECTED', 'INACTIVE')),
    joinDate TEXT DEFAULT NULL,
    reviewNote TEXT DEFAULT NULL,
    FOREIGN KEY (student_id) REFERENCES Student(studentID) ON DELETE CASCADE,
    FOREIGN KEY (club_id) REFERENCES Club(clubID) ON DELETE CASCADE
);

-- FR-10: Enforce duplicate pending application guard at the database level
CREATE UNIQUE INDEX IF NOT EXISTS idx_membership_unique_pending
    ON Membership(student_id, club_id)
    WHERE status = 'PENDING';

CREATE INDEX IF NOT EXISTS idx_membership_club_status
    ON Membership(club_id, status);

-- Phase 5 Community & Governance Tables (schema-ready)
CREATE TABLE IF NOT EXISTS BudgetEntry (
    entryID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER NOT NULL,
    treasurer_id TEXT NOT NULL,
    entryType TEXT NOT NULL CHECK (entryType IN ('INCOME', 'EXPENSE')),
    amount REAL NOT NULL CHECK (amount > 0),
    description TEXT NOT NULL,
    entryDate TEXT NOT NULL,
    FOREIGN KEY (club_id) REFERENCES Club(clubID) ON DELETE CASCADE,
    FOREIGN KEY (treasurer_id) REFERENCES Student(studentID) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS Announcement (
    announcementID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER NOT NULL,
    author_id TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    publishDate TEXT NOT NULL,
    isPinned INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (club_id) REFERENCES Club(clubID) ON DELETE CASCADE,
    FOREIGN KEY (author_id) REFERENCES Student(studentID) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS QuestionAnswer (
    qaID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER NOT NULL,
    student_id TEXT NOT NULL,
    officer_id TEXT DEFAULT NULL,
    questionText TEXT NOT NULL,
    answerText TEXT DEFAULT NULL,
    askedDate TEXT NOT NULL,
    answeredDate TEXT DEFAULT NULL,
    isResolved INTEGER NOT NULL DEFAULT 0,
    isHidden INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (club_id) REFERENCES Club(clubID) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES Student(studentID) ON DELETE CASCADE,
    FOREIGN KEY (officer_id) REFERENCES Student(studentID) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS ClubCharterRequest (
    charterID INTEGER PRIMARY KEY AUTOINCREMENT,
    founder_id TEXT NOT NULL,
    admin_id INTEGER DEFAULT NULL,
    proposedClubName TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL CHECK (category IN ('ENGINEERING', 'SCIENCE', 'ARTS', 'COMMUNITY')),
    mission TEXT NOT NULL,
    constitutionDocUrl TEXT NOT NULL DEFAULT '',
    advisorName TEXT NOT NULL,
    advisorEmail TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED')),
    feedbackNotes TEXT DEFAULT NULL,
    submittedAt TEXT NOT NULL,
    FOREIGN KEY (founder_id) REFERENCES Student(studentID) ON DELETE CASCADE,
    FOREIGN KEY (admin_id) REFERENCES WebsiteAdmin(adminID) ON DELETE SET NULL
);
