"""Environment-driven Flask configuration for RevoTask."""

import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(dotenv_path=BACKEND_ROOT / ".env", override=False)


def _positive_int_from_env(name: str, default: int) -> int:
    raw_value = os.getenv(name, str(default)).strip()
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a positive integer (seconds).") from exc

    if value <= 0:
        raise ValueError(f"{name} must be greater than zero.")
    return value


class Config:
    """Application settings sourced from environment variables."""

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "").strip() or None
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = _positive_int_from_env(
        "JWT_ACCESS_TOKEN_EXPIRES", 3600
    )

    FLASK_ENV = os.getenv("FLASK_ENV", "development").strip().lower()
    DEBUG = FLASK_ENV == "development"

    FRONTEND_URL = os.getenv("FRONTEND_URL", "").strip().rstrip("/")
    CORS_ORIGINS = [FRONTEND_URL] if FRONTEND_URL else []
    CORS_ALLOW_HEADERS = ["Authorization", "Content-Type"]
    CORS_METHODS = ["GET", "POST", "PATCH", "DELETE", "OPTIONS"]
    CORS_SUPPORTS_CREDENTIALS = False

    @classmethod
    def validate_required(cls) -> None:
        """Fail clearly when required deployment configuration is missing."""
        missing = []
        if not cls.SQLALCHEMY_DATABASE_URI:
            missing.append("DATABASE_URL")
        if not cls.JWT_SECRET_KEY:
            missing.append("JWT_SECRET_KEY")
        if not cls.FRONTEND_URL:
            missing.append("FRONTEND_URL")

        if missing:
            names = ", ".join(missing)
            raise RuntimeError(f"Missing required environment variables: {names}")

        if cls.FLASK_ENV not in {"development", "production"}:
            raise ValueError("FLASK_ENV must be 'development' or 'production'.")

        parsed_origin = urlsplit(cls.FRONTEND_URL)
        if (
            parsed_origin.scheme not in {"http", "https"}
            or not parsed_origin.netloc
            or parsed_origin.path not in {"", "/"}
            or parsed_origin.query
            or parsed_origin.fragment
        ):
            raise ValueError(
                "FRONTEND_URL must contain only an http(s) origin, without a path, query, or fragment."
            )
