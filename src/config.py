import os
import tempfile
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Load .env from project root or deployment/.env if present
load_dotenv(os.path.join(BASE_DIR, ".env"))
load_dotenv(os.path.join(BASE_DIR, "deployment", ".env"))


def _parse_bool(value: str | None, default: bool = False) -> bool:
    """Parse a boolean environment variable string."""
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _resolve_path(path_value: str, base_dir: str = BASE_DIR) -> str:
    """Resolve relative paths against the project root."""
    if os.path.isabs(path_value):
        return path_value
    return os.path.abspath(os.path.join(base_dir, path_value))


class BaseConfig:
    """Base configuration shared across all environments."""

    FLASK_ENV = os.getenv("FLASK_ENV", "development")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-insecure-fallback-change-in-prod")

    DATABASE_PATH = _resolve_path(
        os.getenv("DATABASE_PATH", os.path.join("deployment", "zewail_pulse.db"))
    )
    UPLOAD_FOLDER = _resolve_path(os.getenv("UPLOAD_FOLDER", "uploads"))
    MAX_CONTENT_LENGTH = int(
        os.getenv("MAX_UPLOAD_SIZE_BYTES", str(2 * 1024 * 1024))
    )
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg"}

    FRONTEND_ORIGIN = os.getenv("FRONTEND_ORIGIN", "http://127.0.0.1:5000")

    SESSION_COOKIE_HTTPONLY = _parse_bool(
        os.getenv("SESSION_COOKIE_HTTPONLY"), default=True
    )
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = _parse_bool(
        os.getenv("SESSION_COOKIE_SECURE"),
        default=(FLASK_ENV == "production"),
    )

    LOGIN_MAX_ATTEMPTS = int(os.getenv("LOGIN_MAX_ATTEMPTS", "5"))
    LOGIN_LOCKOUT_MINUTES = int(os.getenv("LOGIN_LOCKOUT_MINUTES", "15"))
    RESET_TOKEN_EXPIRY_MINUTES = int(
        os.getenv("RESET_TOKEN_EXPIRY_MINUTES", "60")
    )

    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USE_TLS = _parse_bool(os.getenv("SMTP_USE_TLS"), default=True)
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")

    SCHEDULER_INTERVAL_SECONDS = int(
        os.getenv("SCHEDULER_INTERVAL_SECONDS", "3600")
    )


class DevelopmentConfig(BaseConfig):
    """Local development configuration."""

    DEBUG = True
    SESSION_COOKIE_SECURE = False


class TestingConfig(BaseConfig):
    """Pytest isolated testing configuration."""

    TESTING = True
    DEBUG = True
    SESSION_COOKIE_SECURE = False
    DATABASE_PATH = os.path.join(
        tempfile.gettempdir(), "zewail_pulse_test.db"
    )
    UPLOAD_FOLDER = os.path.join(
        tempfile.gettempdir(), "zewail_pulse_test_uploads"
    )


class ProductionConfig(BaseConfig):
    """Production deployment configuration."""

    DEBUG = False
    SESSION_COOKIE_SECURE = True


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(env_name: str | None = None) -> type[BaseConfig]:
    """Return the configuration class for the given environment name."""
    name = (env_name or os.getenv("FLASK_ENV", "development")).strip().lower()
    return CONFIG_MAP.get(name, DevelopmentConfig)

# =========================================================================
# [B1B-01] BONUS 1B Slot (Dedicated Branch: bonus/blueprints-app-factory)
# Ensure get_config(config_name) strictly validates unknown config names
# (raising ValueError) and supports isolated per-instance TestingConfig DBs
# when create_app("testing") is invoked across concurrent/repeated test runs.
# =========================================================================


