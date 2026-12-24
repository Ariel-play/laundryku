"""Entrypoint aplikasi FastAPI LaundryKu (Fase 6 — REST API terintegrasi)."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.config import get_settings
from backend.audit_log.middleware import AuditLogMiddleware
from backend.audit_log.tracker import set_db_log_sink
from backend.data_access.database import save_audit_log_to_db
from backend.presentation.handlers import register_exception_handlers
from backend.presentation.routes import router

settings = get_settings()

# Sambungkan middleware audit log ke sink database permanen (PostgreSQL)
set_db_log_sink(save_audit_log_to_db)

app = FastAPI(
    title="LaundryKu API",
    description="REST API Sistem Manajemen Laundry Terintegrasi",
    version="1.1.0",
)

app.add_middleware(AuditLogMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Requested-With"],
)

register_exception_handlers(app)
app.include_router(router)
