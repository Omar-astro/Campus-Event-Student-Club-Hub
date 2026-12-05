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
CREATE TABLE IF NOT EXISTS Club (
    clubID INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
        CHECK (length(name) <= 80),
    category TEXT NOT NULL
        CHECK (
            category IN (
                'ENGINEERING',
                'SCIENCE',
                'ARTS',
                'COMMUNITY'
            )
        ),
    mission TEXT,
    vision TEXT,
    logo TEXT
        CHECK (logo IS NULL OR length(logo) <= 255),
    bannerImage TEXT
        CHECK (bannerImage IS NULL OR length(bannerImage) <= 255),
    recruitmentStatus TEXT DEFAULT 'CLOSED'
        CHECK (
            recruitmentStatus IN (
                'OPEN',
                'BY_APPLICATION',
                'CLOSED'
            )
        ),
    meetingSchedule TEXT
        CHECK (meetingSchedule IS NULL OR length(meetingSchedule) <= 120),
    contactEmail TEXT
        CHECK (contactEmail IS NULL OR length(contactEmail) <= 100),
    facultyAdvisorName TEXT
        CHECK (
            facultyAdvisorName IS NULL
            OR length(facultyAdvisorName) <= 100
        )
);

CREATE TABLE IF NOT EXISTS Membership (
    membershipID INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL,
    club_id INTEGER NOT NULL,
    officerRoleTitle TEXT
        CHECK (
            officerRoleTitle IS NULL
            OR length(officerRoleTitle) <= 50
        ),
    committeeAssigned TEXT
        CHECK (
            committeeAssigned IS NULL
            OR length(committeeAssigned) <= 50
        ),
    committeePreference TEXT
        CHECK (
            committeePreference IS NULL
            OR length(committeePreference) <= 50
        ),
    statement TEXT,
    status TEXT NOT NULL
        CHECK (
            status IN (
                'PENDING',
                'ACTIVE',
                'REJECTED',
                'INACTIVE'
            )
        ),
    joinDate TEXT NOT NULL,
    reviewNote TEXT,

    FOREIGN KEY (student_id) REFERENCES Student(studentID)
        ON DELETE CASCADE,

    FOREIGN KEY (club_id) REFERENCES Club(clubID)
        ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS
idx_membership_pending_unique
ON Membership(student_id, club_id)
WHERE status = 'PENDING';

CREATE TABLE IF NOT EXISTS BudgetEntry (
    entryID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER NOT NULL,
    treasurer_id TEXT NOT NULL,
    entryType TEXT NOT NULL,
    amount REAL NOT NULL CHECK (amount > 0),
    description TEXT,
    entryDate TEXT NOT NULL,

    FOREIGN KEY (club_id) REFERENCES Club(clubID),
    FOREIGN KEY (treasurer_id) REFERENCES Student(studentID)
);

CREATE TABLE IF NOT EXISTS Announcement (
    announcementID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER NOT NULL,
    author_id TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    publishDate TEXT NOT NULL,
    isPinned INTEGER DEFAULT 0
        CHECK (isPinned IN (0, 1)),

    FOREIGN KEY (club_id) REFERENCES Club(clubID)
        ON DELETE CASCADE,

    FOREIGN KEY (author_id) REFERENCES Student(studentID)
);

CREATE TABLE IF NOT EXISTS QuestionAnswer (
    qaID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER NOT NULL,
    student_id TEXT NOT NULL,
    officer_id TEXT,
    questionText TEXT NOT NULL,
    answerText TEXT,
    askedDate TEXT NOT NULL,
    answeredDate TEXT,
    isResolved INTEGER DEFAULT 0
        CHECK (isResolved IN (0, 1)),
    isHidden INTEGER DEFAULT 0
        CHECK (isHidden IN (0, 1)),

    FOREIGN KEY (club_id) REFERENCES Club(clubID)
        ON DELETE CASCADE,

    FOREIGN KEY (student_id) REFERENCES Student(studentID),

    FOREIGN KEY (officer_id) REFERENCES Student(studentID)
);

CREATE TABLE IF NOT EXISTS ClubCharterRequest (
    charterID INTEGER PRIMARY KEY AUTOINCREMENT,
    founder_id TEXT NOT NULL,
    admin_id INTEGER,
    proposedClubName TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL,
    mission TEXT NOT NULL,
    constitutionDocUrl TEXT,
    advisorName TEXT NOT NULL,
    advisorEmail TEXT NOT NULL,
    status TEXT NOT NULL,
    feedbackNotes TEXT,
    submittedAt TEXT NOT NULL,

    FOREIGN KEY (founder_id) REFERENCES Student(studentID),

    FOREIGN KEY (admin_id) REFERENCES WebsiteAdmin(adminID)
);

CREATE TABLE IF NOT EXISTS Venue (
    venueID INTEGER PRIMARY KEY AUTOINCREMENT,
    buildingName TEXT NOT NULL CHECK(length(buildingName) <= 60),
    roomNumber TEXT NOT NULL CHECK(length(roomNumber) <= 30),
    seatingCapacity INTEGER NOT NULL CHECK(seatingCapacity > 0),
    UNIQUE(buildingName, roomNumber)
);

CREATE TABLE IF NOT EXISTS Event (
    eventID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER REFERENCES Club(clubID) ON DELETE SET NULL,
    venue_id INTEGER NOT NULL REFERENCES Venue(venueID),
    title TEXT NOT NULL CHECK(length(title) <= 120),
    description TEXT,
    category TEXT CHECK(category IS NULL OR length(category) <= 40),
    majorFocus TEXT CHECK(majorFocus IS NULL OR length(majorFocus) <= 50),
    eventDate TEXT NOT NULL,
    startTime TEXT NOT NULL,
    endTime TEXT NOT NULL,
    capacity INTEGER NOT NULL CHECK(capacity > 0),
    posterImage TEXT CHECK(posterImage IS NULL OR length(posterImage) <= 255),
    approvalStatus TEXT NOT NULL CHECK(approvalStatus IN ('APPROVED', 'CANCELLED'))
);

CREATE TABLE IF NOT EXISTS EventRegistration (
    registrationID INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL REFERENCES Student(studentID) ON DELETE CASCADE,
    event_id INTEGER NOT NULL REFERENCES Event(eventID) ON DELETE CASCADE,
    registrationDate TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('REGISTERED', 'CANCELLED')),
    attendanceStatus TEXT NOT NULL DEFAULT 'ABSENT'
        CHECK(attendanceStatus IN ('PRESENT', 'ABSENT')),
    ticketCode TEXT NOT NULL UNIQUE CHECK(length(ticketCode) <= 32),
    checkedInAt TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_registration_active_unique
    ON EventRegistration(student_id, event_id) WHERE status = 'REGISTERED';

CREATE TABLE IF NOT EXISTS Bookmark (
    bookmarkID INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id TEXT NOT NULL REFERENCES Student(studentID) ON DELETE CASCADE,
    event_id INTEGER NOT NULL REFERENCES Event(eventID) ON DELETE CASCADE,
    reminderSent INTEGER NOT NULL DEFAULT 0 CHECK(reminderSent IN (0, 1)),
    createdAt TEXT NOT NULL,
    UNIQUE(student_id, event_id)
);

CREATE TABLE IF NOT EXISTS EventProposal (
    proposalID INTEGER PRIMARY KEY AUTOINCREMENT,
    club_id INTEGER NOT NULL REFERENCES Club(clubID),
    venue_id INTEGER NOT NULL REFERENCES Venue(venueID),
    admin_id INTEGER REFERENCES WebsiteAdmin(adminID),
    event_id INTEGER REFERENCES Event(eventID),
    title TEXT NOT NULL,
    description TEXT,
    category TEXT,
    requestedDate TEXT NOT NULL,
    startTime TEXT NOT NULL,
    endTime TEXT NOT NULL,
    expectedAttendance INTEGER,
    status TEXT NOT NULL,
    adminFeedback TEXT,
    submittedAt TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_event_date_cat_major
    ON Event(eventDate, category, majorFocus);
CREATE INDEX IF NOT EXISTS idx_event_approval_date
    ON Event(approvalStatus, eventDate, startTime);
CREATE INDEX IF NOT EXISTS idx_reg_event_status
    ON EventRegistration(event_id, status);
CREATE INDEX IF NOT EXISTS idx_membership_club_status
    ON Membership(club_id, status);
CREATE INDEX IF NOT EXISTS idx_bookmark_student
    ON Bookmark(student_id);

CREATE TRIGGER IF NOT EXISTS trg_event_capacity_insert
BEFORE INSERT ON Event
WHEN NEW.capacity > (SELECT seatingCapacity FROM Venue WHERE venueID = NEW.venue_id)
BEGIN
    SELECT RAISE(ABORT, 'Event capacity exceeds venue seating capacity');
END;

CREATE TRIGGER IF NOT EXISTS trg_event_capacity_update
BEFORE UPDATE OF capacity, venue_id ON Event
WHEN NEW.capacity > (SELECT seatingCapacity FROM Venue WHERE venueID = NEW.venue_id)
BEGIN
    SELECT RAISE(ABORT, 'Event capacity exceeds venue seating capacity');
END;