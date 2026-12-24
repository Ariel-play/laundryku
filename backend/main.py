"""Aplikasi FastAPI awal LaundryKu (akan dilengkapi tiap fase)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.config import get_settings

settings = get_settings()

app = FastAPI(
    title="LaundryKu API",
    description="REST API Sistem Manajemen Laundry Terintegrasi",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.get("/health", tags=["Sistem"])
def health_check() -> dict[str, str]:
    """Memeriksa apakah server backend sedang berjalan."""
    return {"status": "ok", "app": "LaundryKu", "env": settings.app_env}
