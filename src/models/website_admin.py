"""
=========================================================================
[P5-29] Model: WebsiteAdmin (FR-20 — Platform Governance & Min-1 Admin Guard)
Owner: Omar Ashraf (202400725) | Branch: feature/p5-admin-governance-devops
=========================================================================
What needs to be built here (per SRS FR-20, Constraint #6, UC-22 & SDD Section 4.2.2):
- Table: WebsiteAdmin (adminID, userID, adminStaffEmail, departmentOffice, permissionsLevel)
  joined with User (userID, email, role='ADMIN', isVerified, createdAt).
- Valid permissionsLevel: 'SUPER_ADMIN', 'EVENT_MODERATOR'
- Class: WebsiteAdmin
  Methods to implement:
  1. getByUserId(user_id) & getById(admin_id):
     - Return WebsiteAdmin record joined with User email/isVerified/role.
  2. listAll():
     - Return all WebsiteAdmin records with active status (User.isVerified == 1 and User.role == 'ADMIN').
  3. countActiveAdmins(conn=None):
     - SELECT COUNT(*) FROM WebsiteAdmin wa JOIN User u ON u.userID = wa.userID
       WHERE u.role = 'ADMIN' AND u.isVerified = 1.
  4. isLastActiveAdmin(admin_id, conn=None):
     - Return True if active admin count <= 1 and target admin_id is that active admin.
  5. deactivate(target_admin_id, acting_admin_user_id, ip_address=None):
     - CORE SYSTEM INVARIANT GUARD (SRS Constraint #6 & Scenario 20.3):
       Inside write_transaction() (BEGIN IMMEDIATE):
       a. Check isLastActiveAdmin(target_admin_id, conn=conn).
       b. If True -> ABORT and raise InvariantViolationError(
            "Invariant Violation: Minimum 1 Administrator Required"
          ) -> Controller returns HTTP 409.
       c. Otherwise deactivate (set User.isVerified = 0 or delete admin record) and log
          AuditLog('ADMIN_DEACTIVATED', f'WebsiteAdmin:{target_admin_id}', ...).
  6. createAdmin(email, password, admin_staff_email, department_office, permissions_level,
                 acting_admin_user_id, ip_address=None):
     - Only callable by SUPER_ADMIN. Hash password with Argon2id, create User(role='ADMIN')
       and WebsiteAdmin inside write_transaction(), record AuditLog('ADMIN_CREATED', ...).
=========================================================================
"""
