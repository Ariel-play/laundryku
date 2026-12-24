"""Aplikasi FastAPI LaundryKu — dilengkapi middleware Audit Log (Fase 3)."""

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.config import get_settings
from backend.audit_log.middleware import AuditLogMiddleware
from backend.audit_log.tracker import memory_log_tracker

settings = get_settings()

app = FastAPI(
    title="LaundryKu API",
    description="REST API Sistem Manajemen Laundry Terintegrasi",
    version="1.0.0",
)

app.add_middleware(AuditLogMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Global handler agar exception sistem tidak membocorkan detail sensitif."""
    return JSONResponse(
        status_code=500,
        content={"detail": "Terjadi kesalahan internal pada server."},
    )


@app.get("/health", tags=["Sistem"])
def health_check() -> dict[str, str]:
    """Memeriksa apakah server backend sedang berjalan."""
    return {"status": "ok", "app": "LaundryKu", "env": settings.app_env}


@app.get("/api/audit-logs/summary", tags=["Audit Log"])
def get_audit_log_summary() -> dict:
    """Mengembalikan ringkasan audit log di memori (akan dibatasi Admin pada Fase 5)."""
    return memory_log_tracker.get_summary()


@app.get("/api/dev/trigger-500", tags=["Pengembangan"])
def trigger_500_for_demo() -> dict:
    """Endpoint simulasi error 500 — hanya aktif pada mode development/test."""
    current_settings = get_settings()
    if not current_settings.is_development:
        raise HTTPException(status_code=404, detail="Endpoint tidak ditemukan.")
    raise RuntimeError("Simulasi error 500 mode development.")
