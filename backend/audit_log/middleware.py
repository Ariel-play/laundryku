"""Middleware FastAPI untuk mencatat setiap request ke MemoryLogTracker dan database."""

from typing import Awaitable, Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from backend.audit_log.tracker import (
    LogEntry,
    memory_log_tracker,
    persist_audit_event,
    redact_endpoint,
)


def _extract_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class AuditLogMiddleware(BaseHTTPMiddleware):
    """Mencatat IP, endpoint (disamarkan), metode HTTP, dan kode status setiap request."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        ip_address = _extract_client_ip(request)
        safe_endpoint = redact_endpoint(request.url.path)

        try:
            response = await call_next(request)
            status_code = response.status_code
        except Exception:
            # Tangkap error tak terduga agar aplikasi tidak mati dan status 500 tetap tercatat
            status_code = 500
            response = JSONResponse(
                status_code=500,
                content={"detail": "Terjadi kesalahan internal pada server."},
            )

        entry = LogEntry(
            ip_address=ip_address,
            endpoint=safe_endpoint,
            status_code=int(status_code),
        )
        memory_log_tracker.record_log(entry)

        user_id = getattr(request.state, "user_id", None)
        persist_audit_event(
            {
                "ip_address": ip_address,
                "endpoint": safe_endpoint,
                "method": request.method,
                "status_code": int(status_code),
                "user_id": user_id,
                "action": f"{request.method} {safe_endpoint}",
                "detail": f"HTTP {status_code}",
            }
        )
        return response
