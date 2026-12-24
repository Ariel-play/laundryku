"""Konfigurasi aplikasi berbasis environment variable (.env)."""

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Muat file .env di root proyek jika tersedia
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(dotenv_path=ROOT_DIR / ".env", override=False)


class Settings:
    """Menampung konfigurasi runtime LaundryKu tanpa hardcode rahasia."""

    def __init__(self) -> None:
        self.app_env: str = os.getenv("APP_ENV", "development").strip().lower()
        self.app_host: str = os.getenv("APP_HOST", "0.0.0.0").strip()
        self.app_port: int = int(os.getenv("APP_PORT", "8000"))

        self.secret_token: str = os.getenv("SECRET_TOKEN", "").strip()
        self.jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "").strip()
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256").strip()
        self.jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))

        self.database_url: str = os.getenv("DATABASE_URL", "").strip()
        self.test_database_url: str = os.getenv("TEST_DATABASE_URL", "").strip()

        raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000")
        self.cors_origins: list[str] = [
            origin.strip() for origin in raw_origins.split(",") if origin.strip()
        ]

        self.ws_server_url: str = os.getenv("WS_SERVER_URL", "http://localhost:4000").strip()
        self.ws_internal_token: str = os.getenv("WS_INTERNAL_TOKEN", "").strip()

        self.ai_simulate_failure: bool = (
            os.getenv("AI_SIMULATE_FAILURE", "false").strip().lower() == "true"
        )
        self.notifier_simulate_failure: bool = (
            os.getenv("NOTIFIER_SIMULATE_FAILURE", "false").strip().lower() == "true"
        )

    @property
    def is_development(self) -> bool:
        """True hanya saat aplikasi berjalan pada mode development/test."""
        return self.app_env in {"development", "dev", "local", "test"}


@lru_cache
def get_settings() -> Settings:
    """Mengembalikan instance Settings tunggal (singleton ringan)."""
    return Settings()
