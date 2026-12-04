# ============================================================================
# Zewail Pulse — Application Configuration Template
# Reference: SDD Section 2.2, 3.3 & SRS Section 2.6 / 3.4 (NFR-2)
# Note: Code removed — replace placeholder comment with Config classes.
# ============================================================================

# [PH-10] Flask Configuration & Security Constants
# What needs to be built here:
# - Define BaseConfig reading environment variables via os.getenv / python-dotenv:
#   SECRET_KEY, DATABASE_PATH, UPLOAD_FOLDER, MAX_CONTENT_LENGTH (2 * 1024 * 1024 bytes),
#   ALLOWED_IMAGE_EXTENSIONS ({'png', 'jpg', 'jpeg'}), FRONTEND_ORIGIN,
#   SESSION_COOKIE_HTTPONLY (True), SESSION_COOKIE_SAMESITE ('Lax'), SESSION_COOKIE_SECURE (prod True),
#   LOGIN_MAX_ATTEMPTS (5), LOGIN_LOCKOUT_MINUTES (15), RESET_TOKEN_EXPIRY_MINUTES (60),
#   SMTP_HOST, SMTP_PORT, SMTP_USE_TLS, SMTP_USER, SMTP_PASSWORD.
# - Define DevelopmentConfig and TestingConfig (isolated temp DB path for pytest).
