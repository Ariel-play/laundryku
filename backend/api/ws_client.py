"""Pengirim event internal dari FastAPI ke server WebSocket (Socket.IO)."""

from typing import Any

import httpx

from backend.api.config import get_settings


def publish_ws_event(payload: dict[str, Any]) -> None:
    """Mengirim perubahan status ke endpoint internal Node.js bertoken (best-effort)."""
    settings = get_settings()
    if not settings.ws_server_url or not settings.ws_internal_token:
        return
    url = f"{settings.ws_server_url.rstrip('/')}/internal/events"
    headers = {"x-internal-token": settings.ws_internal_token}
    try:
        # Timeout singkat agar kegagalan WebSocket tidak menghambat transaksi utama
        with httpx.Client(timeout=1.5) as client:
            client.post(url, json=payload, headers=headers)
    except Exception:
        # Jika server WebSocket sedang mati, transaksi database tetap dianggap berhasil
        pass
