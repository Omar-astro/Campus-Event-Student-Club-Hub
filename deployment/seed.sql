-- ============================================================================
-- Zewail Pulse — Phase 4 Sample / Seed Data Template (SQLite)
-- Reference: Phase 4 Deliverable ("sample/seed data") & SRS FR-01..FR-12
-- Note: Code removed — replace each numbered placeholder with SQL INSERTs.
-- ============================================================================

-- [PH-04] Seed Users, WebsiteAdmin & Students (including Club Officers)
-- What needs to be built here:
-- - Insert at least 1 active WebsiteAdmin user (role='ADMIN', @zewailcity.edu.eg) + WebsiteAdmin row
--   to uphold the minimum-1-admin system invariant.
-- - Insert 4-6 sample Student users (role='STUDENT', valid Argon2id password hashes, isVerified=1)
--   with corresponding Student records (studentID format '202XXXXXX', varied majors & cohortYears 2020-2030).
-- - Include sample students who serve as Club Officers (e.g., President, Event Head) so FR-07 roster check-in
--   and FR-11/FR-12 officer workflows can be tested immediately in Phase 4.

-- Seed passwords: Admin@1234 (admin), Student@1234 (students)

INSERT OR IGNORE INTO User (email, passwordHash, role, isVerified)
VALUES ('admin@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$ovP4m4/TGj/1o8+baPdMLw$OMAdstreqkmxWX5bpaJ1p8AFlQfy0gTVbsIGvSp8I0w', 'ADMIN', 1);

INSERT OR IGNORE INTO WebsiteAdmin (userID, adminStaffEmail, departmentOffice, permissionsLevel)
VALUES (
    (SELECT userID FROM User WHERE email = 'admin@zewailcity.edu.eg'),
    'studentlife-admin@zewailcity.edu.eg',
    'Student Life & Activities Office',
    'SUPER_ADMIN'
);

INSERT OR IGNORE INTO User (email, passwordHash, role, isVerified)
VALUES ('s-omar.ashraf@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1);

INSERT OR IGNORE INTO User (email, passwordHash, role, isVerified)
VALUES ('s-abdelrahman.rabee@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1);

INSERT OR IGNORE INTO User (email, passwordHash, role, isVerified)
VALUES ('s-ahmad.magdy@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1);

INSERT OR IGNORE INTO User (email, passwordHash, role, isVerified)
VALUES ('s-mazen.mohamed@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1);

INSERT OR IGNORE INTO User (email, passwordHash, role, isVerified)
VALUES ('s-youssef.tarek@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1);

INSERT OR IGNORE INTO Student (studentID, userID, fullName, phoneNumber, major, cohortYear, bio, profilePicture)
VALUES (
    '202400725',
    (SELECT userID FROM User WHERE email = 's-omar.ashraf@zewailcity.edu.eg'),
    'Omar Ashraf',
    '01000000725',
    'CSAI',
    2024,
    'CSAI student interested in software engineering and campus tech clubs.',
    NULL
);

INSERT OR IGNORE INTO Student (studentID, userID, fullName, phoneNumber, major, cohortYear, bio, profilePicture)
VALUES (
    '202400911',
    (SELECT userID FROM User WHERE email = 's-abdelrahman.rabee@zewailcity.edu.eg'),
    'Abdelrahman Rabee',
    '01000000911',
    'CSAI',
    2024,
    'Event organizer and robotics enthusiast.',
    NULL
);

INSERT OR IGNORE INTO Student (studentID, userID, fullName, phoneNumber, major, cohortYear, bio, profilePicture)
VALUES (
    '202400517',
    (SELECT userID FROM User WHERE email = 's-ahmad.magdy@zewailcity.edu.eg'),
    'Ahmad Magdy',
    '01000000517',
    'CSAI',
    2024,
    'Building student communities and managing club operations.',
    NULL
);

INSERT OR IGNORE INTO Student (studentID, userID, fullName, phoneNumber, major, cohortYear, bio, profilePicture)
VALUES (
    '202300142',
    (SELECT userID FROM User WHERE email = 's-mazen.mohamed@zewailcity.edu.eg'),
    'Mazen Mohamed',
    '01000000142',
    'Nanotechnology',
    2023,
    'Research assistant and science outreach volunteer.',
    NULL
);

INSERT OR IGNORE INTO Student (studentID, userID, fullName, phoneNumber, major, cohortYear, bio, profilePicture)
VALUES (
    '202500318',
    (SELECT userID FROM User WHERE email = 's-youssef.tarek@zewailcity.edu.eg'),
    'Youssef Tarek',
    '01000000318',
    'Aerospace Engineering',
    2025,
    NULL,
    NULL
);


-- [PH-05] Seed Venues, Clubs, Memberships, Events, Registrations & Bookmarks
-- What needs to be built here:
-- - Insert 3-5 campus Venues (e.g., Nano Tech Lab 102, Ahmed Zewail Grand Hall, Engineering Atrium) with realistic seatingCapacity.
-- - Insert 4 recognized Clubs spanning ENGINEERING, SCIENCE, ARTS, COMMUNITY with varied recruitmentStatus
--   (OPEN, BY_APPLICATION, CLOSED) so FR-09 and FR-10 can be demonstrated.
-- - Insert active Officer memberships (at least 1 active officer per club), active general members, and 2-3 PENDING applications for FR-11.
-- - Insert 5-6 APPROVED Events (including at least 1 official university event with club_id = NULL, 1 nearly-full event to test capacity/Full badge,
--   and 1 event starting in ~24h to test reminder dispatch).
-- - Insert sample EventRegistration rows (with unique ticketCodes) and Bookmark rows for dashboard & capacity verification.
