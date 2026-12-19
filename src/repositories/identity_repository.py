"""
=========================================================================
[B1C-02] BONUS 1C (+1.0 Grade): Identity & Governance Repositories
Owner: Omar Ashraf (202400725) | Dedicated Branch: bonus/repository-pattern
=========================================================================
What needs to be built here:
Extract all SQL queries from identity/admin models into dedicated repositories extending BaseRepository:
1. UserRepository: find_by_email, find_by_id, create_student_with_user, increment_failed_attempts,
   reset_failed_attempts, update_password.
2. StudentRepository: get_by_student_id, get_by_user_id, update_profile, update_avatar,
   fetch_dashboard_aggregates.
3. WebsiteAdminRepository: get_by_user_id, list_all, count_active, deactivate_admin, create_admin.
4. PasswordResetTokenRepository: create_token, find_valid_by_hash, mark_used, purge_expired.
5. AuditLogRepository: insert_entry, list_recent.
- Refactor `src/models/{user,student,website_admin,password_reset_token,audit_log}.py` and their
  controllers to delegate all persistence through these repositories.
=========================================================================
"""
