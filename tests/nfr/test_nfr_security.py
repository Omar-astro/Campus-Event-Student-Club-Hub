"""
=========================================================================
[P5-40] NFR-2 Security Verification Suite (Automated Pytest Security Audit)
Owner: Ahmad Magdy (202400517) | Branch: feature/p5-club-content-budget-branding
=========================================================================
What needs to be built here (per SRS Section 3.4 — NFR-2 Security):
- Traces to: FR-01, FR-02, FR-11, FR-17, FR-19, FR-20
- Pass Criteria to prove & document in FinalReport.pdf:
  1. Password Hashing Invariant: Every stored User.passwordHash begins with '$argon2id$';
     plaintext passwords never appear in DB or AuditLog.
  2. Brute-Force Lockout: 5 consecutive failed logins trigger HTTP 423 + 15-minute lockedUntil
     + AuditLog('LOCKOUT') record.
  3. RBAC Enforcement: Unauthenticated -> 401; STUDENT accessing /api/admin/* -> 403;
     non-officer student accessing officer endpoints -> 403; non-treasurer accessing budget POST -> 403.
  4. SQL Injection Defense: Parameterized queries resist payloads like `' OR '1'='1` on login,
     event search, club search, and charter name check.
  5. File Upload Sanitization: Disguised non-image payload (.exe renamed .png) rejected by Pillow verify();
     files > 2MB rejected with 413/400.
  6. Production Security Config: ProductionConfig sets SESSION_COOKIE_HTTPONLY=True,
     SESSION_COOKIE_SECURE=True, DEBUG=False.
=========================================================================
"""
