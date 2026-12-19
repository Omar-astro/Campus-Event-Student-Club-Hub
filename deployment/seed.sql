PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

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


INSERT OR IGNORE INTO User (email, passwordHash, role, isVerified)
VALUES
('202401001@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1),
('202401002@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1),
('ahmed@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1),
('omar@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1),
('nour@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1),
('mariam@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1),
('youssef@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1),
('salma@zewailcity.edu.eg', '$argon2id$v=19$m=65536,t=3,p=4$DyfS2zyGQkOzlkmgAeprng$ufzpG3noZh4mWWxfuzBLW6zksahZlJ9fgAXlN3Kggwk', 'STUDENT', 1);

INSERT OR IGNORE INTO Student
(studentID, userID, fullName, phoneNumber, major, cohortYear, bio)
VALUES
(
    '202401001',
    (SELECT userID FROM User WHERE email='202401001@zewailcity.edu.eg'),
    'Hana Mostafa',
    '01010001001',
    'Communications & Information Engineering',
    2024,
    'Active student club member interested in embedded systems.'
),
(
    '202401002',
    (SELECT userID FROM User WHERE email='202401002@zewailcity.edu.eg'),
    'Ziad Adel',
    '01010001002',
    'Nanotechnology',
    2024,
    'Focused on nanotechnology seminars and lab sessions.'
),
(
    '202400001',
    (SELECT userID FROM User WHERE email='ahmed@zewailcity.edu.eg'),
    'Ahmed Mohamed',
    '01010000001',
    'Computer Science & AI',
    2024,
    'Interested in software engineering and AI.'
),
(
    '202400002',
    (SELECT userID FROM User WHERE email='omar@zewailcity.edu.eg'),
    'Omar Ali',
    '01010000002',
    'Communications & Information Engineering',
    2024,
    'Interested in robotics and technology.'
),
(
    '202300003',
    (SELECT userID FROM User WHERE email='nour@zewailcity.edu.eg'),
    'Nour Hassan',
    '01010000003',
    'Computer Science & AI',
    2023,
    'Interested in data analysis.'
),
(
    '202300004',
    (SELECT userID FROM User WHERE email='mariam@zewailcity.edu.eg'),
    'Mariam Ahmed',
    '01010000004',
    'Nanotechnology',
    2023,
    'Interested in scientific research.'
),
(
    '202500005',
    (SELECT userID FROM User WHERE email='youssef@zewailcity.edu.eg'),
    'Youssef Khaled',
    '01010000005',
    'Aerospace Engineering',
    2025,
    'Interested in engineering projects.'
),
(
    '202200006',
    (SELECT userID FROM User WHERE email='salma@zewailcity.edu.eg'),
    'Salma Ibrahim',
    '01010000006',
    'Materials Science',
    2022,
    'Interested in creative activities.'
);

INSERT OR IGNORE INTO Venue (buildingName, roomNumber, seatingCapacity) VALUES
('Nano Technology Building', 'Lab 102', 40),
('Ahmed Zewail Building', 'Grand Hall', 200),
('Engineering Building', 'Atrium', 80),
('Main Campus', 'Conference Room 1', 30);

INSERT OR IGNORE INTO Club
(name, category, mission, vision, recruitmentStatus, meetingSchedule, contactEmail, facultyAdvisorName)
VALUES
('AI Club', 'ENGINEERING', 'Promoting artificial intelligence, robotics, and machine learning.', 'Building an AI-driven student community.', 'OPEN', 'Sunday 2:00 PM', 'ai.club@zewailcity.edu.eg', 'Dr. Ahmed Hassan'),
('Science Club', 'SCIENCE', 'Encouraging scientific research and discovery.', 'Supporting student research and innovation.', 'BY_APPLICATION', 'Monday 1:00 PM', 'science.club@zewailcity.edu.eg', 'Dr. Mona Ali'),
('Creative Arts Club', 'ARTS', 'Developing artistic and creative student skills.', 'Creating an active artistic community.', 'CLOSED', 'Tuesday 3:00 PM', 'arts.club@zewailcity.edu.eg', 'Dr. Sara Mahmoud'),
('Community Service Club', 'COMMUNITY', 'Organizing volunteering and community initiatives.', 'Making a positive impact on society.', 'OPEN', 'Wednesday 12:00 PM', 'community.club@zewailcity.edu.eg', 'Dr. Karim Adel');

WITH membership_seed(student_id, club_name, officer_role, committee, preference, statement, status) AS (
    VALUES
    ('202400911', 'AI Club', 'Event Head', 'Events', 'Events', 'Coordinating technical events and workshops.', 'ACTIVE'),
    ('202400001', 'AI Club', 'President', 'Management', 'Management', 'Leading club activities.', 'ACTIVE'),
    ('202401001', 'AI Club', NULL, 'Development', 'Development', 'Participating in technical tracks.', 'ACTIVE'),
    ('202300003', 'Science Club', 'Event Head', 'Events', 'Events', 'Managing scientific events.', 'ACTIVE'),
    ('202400001', 'Science Club', NULL, 'Research', 'Research', 'Interested in scientific research.', 'ACTIVE'),
    ('202300004', 'Creative Arts Club', 'President', 'Management', 'Management', 'Managing artistic activities.', 'ACTIVE'),
    ('202400002', 'Community Service Club', 'Event Head', 'Events', 'Events', 'Organizing community initiatives.', 'ACTIVE'),
    ('202500005', 'Community Service Club', NULL, 'Volunteering', 'Volunteering', 'Interested in community service.', 'ACTIVE'),
    ('202500005', 'AI Club', NULL, NULL, 'Development', 'Interested in AI club activities.', 'ACTIVE'),
    ('202400002', 'AI Club', NULL, NULL, 'Development', 'I would like to join the AI Club.', 'PENDING'),
    ('202500005', 'Science Club', NULL, NULL, 'Research', 'I am interested in research.', 'PENDING'),
    ('202200006', 'Creative Arts Club', NULL, NULL, 'Design', 'I want to participate in creative activities.', 'PENDING')
)
INSERT INTO Membership
(student_id, club_id, officerRoleTitle, committeeAssigned, committeePreference, statement, status, joinDate)
SELECT m.student_id, c.clubID, m.officer_role, m.committee, m.preference, m.statement, m.status, datetime('now')
FROM membership_seed m JOIN Club c ON c.name = m.club_name
WHERE NOT EXISTS (
    SELECT 1 FROM Membership old
    WHERE old.student_id = m.student_id AND old.club_id = c.clubID AND old.status = m.status
);

WITH event_seed(club_name, building_name, room_number, title, description, category, major_focus, event_date, start_time, end_time, capacity) AS (
    VALUES
    ('AI Club', 'Nano Technology Building', 'Lab 102', 'Autonomous Robotics & ROS2 Bootcamp', 'Hands-on robotics navigation, perception, and ROS2 simulation workshop.', 'Academic', 'Computer Science & AI', date('now', '+7 days'), '14:00', '17:00', 30),
    (NULL, 'Ahmed Zewail Building', 'Grand Hall', 'Zewail City Annual University Day', 'An official university celebration open to all students across campus.', 'Cultural', 'All Majors', date('now', '+14 days'), '09:00', '17:00', 150),
    ('Science Club', 'Main Campus', 'Conference Room 1', 'Quantum Algorithms Hands-On Lab', 'Interactive lab building quantum circuits and Grover search experiments.', 'Academic', 'Computer Science & AI', date('now', '+5 days'), '12:00', '15:00', 3),
    ('Science Club', 'Ahmed Zewail Building', 'Grand Hall', 'Scientific Research Seminar', 'A seminar discussing current nanotechnology and scientific research.', 'Academic', 'Nanotechnology', date('now', '+1 day'), time('now', '+1 day'), time('now', '+1 day', '+2 hours'), 40),
    ('Creative Arts Club', 'Main Campus', 'Conference Room 1', 'Creative Design Exhibition', 'An exhibition showcasing student creative projects and campus photography.', 'Cultural', 'All Majors', date('now', '+10 days'), '11:00', '15:00', 25),
    ('Community Service Club', 'Engineering Building', 'Atrium', 'Community Volunteering Social Day', 'A campus volunteering meetup and community service mixer.', 'Social', 'All Majors', date('now', '+20 days'), '09:00', '14:00', 30)
)
INSERT INTO Event
(club_id, venue_id, title, description, category, majorFocus, eventDate, startTime, endTime, capacity, posterImage, approvalStatus)
SELECT c.clubID, v.venueID, e.title, e.description, e.category, e.major_focus,
       e.event_date, e.start_time, e.end_time, e.capacity, NULL, 'APPROVED'
FROM event_seed e
LEFT JOIN Club c ON c.name = e.club_name
JOIN Venue v ON v.buildingName = e.building_name AND v.roomNumber = e.room_number
WHERE NOT EXISTS (SELECT 1 FROM Event old WHERE old.title = e.title);

WITH registration_seed(student_id, event_title, ticket_code) AS (
    VALUES
    ('202400725', 'Autonomous Robotics & ROS2 Bootcamp', 'ZP-ROB-0001'),
    ('202400001', 'Autonomous Robotics & ROS2 Bootcamp', 'ZP-ROB-0002'),
    ('202400001', 'Zewail City Annual University Day', 'ZP-UNI-0001'),
    ('202401002', 'Quantum Algorithms Hands-On Lab', 'ZP-QTM-0001'),
    ('202400725', 'Quantum Algorithms Hands-On Lab', 'ZP-QTM-0002'),
    ('202300003', 'Scientific Research Seminar', 'ZP-RES-0001'),
    ('202300004', 'Scientific Research Seminar', 'ZP-RES-0002')
)
INSERT INTO EventRegistration
(student_id, event_id, registrationDate, status, attendanceStatus, ticketCode)
SELECT r.student_id, e.eventID, datetime('now'), 'REGISTERED', 'ABSENT', r.ticket_code
FROM registration_seed r JOIN Event e ON e.title = r.event_title
WHERE NOT EXISTS (SELECT 1 FROM EventRegistration x WHERE x.ticketCode = r.ticket_code)
  AND NOT EXISTS (
      SELECT 1 FROM EventRegistration x
      WHERE x.student_id = r.student_id AND x.event_id = e.eventID AND x.status = 'REGISTERED'
  );

WITH bookmark_seed(student_id, event_title) AS (
    VALUES
    ('202401002', 'Scientific Research Seminar'),
    ('202500005', 'Autonomous Robotics & ROS2 Bootcamp'),
    ('202200006', 'Creative Design Exhibition')
)
INSERT OR IGNORE INTO Bookmark (student_id, event_id, reminderSent, createdAt)
SELECT b.student_id, e.eventID, 0, datetime('now')
FROM bookmark_seed b JOIN Event e ON e.title = b.event_title;

COMMIT;

-- =========================================================================
-- [P5-02] Phase 5 Seed Data Expansion (Omar Ashraf)
-- What needs to be added here (inside transaction, idempotent INSERT OR IGNORE):
-- 1. Assign a seeded Club Treasurer (officerRoleTitle = 'Treasurer') in AI Club
--    and/or Science Club so FR-13 Budget Ledger workflows can be tested & demoed.
-- 2. Optional second WebsiteAdmin ('EVENT_MODERATOR') or keep 1 active admin for
--    testing FR-20 Minimum-1-Admin Invariant (document clearly in tests).
-- 3. Sample Announcements (1 pinned + 1 regular) for AI Club & Science Club (FR-13).
-- 4. Sample BudgetEntry rows (ALLOCATION + EXPENSE) for AI Club (FR-13).
-- 5. Sample QuestionAnswer rows (1 unanswered, 1 answered, 1 resolved) (FR-14).
-- 6. Sample EventProposal rows (1 PENDING hold on a venue) for Admin review demo (FR-16/17).
-- 7. Sample ClubCharterRequest row (1 PENDING charter) for Admin activation demo (FR-18/19).
-- =========================================================================

