"""Abstraksi notifikasi berbasis DIP (Materi 2)."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any


class INotifier(ABC):
    """Interface pengirim notifikasi status pesanan ke pelanggan."""

    channel_name: str

    @abstractmethod
    def send(self, recipient: str, message: str) -> dict[str, Any]:
        """Mengirim pesan notifikasi dan mengembalikan status pengiriman."""


class WhatsAppMockNotifier(INotifier):
    """Simulasi pengirim pesan WhatsApp (tidak memakai API berbayar)."""

    channel_name = "whatsapp_mock"

    def send(self, recipient: str, message: str) -> dict[str, Any]:
        if not recipient or not message:
            raise ValueError("Penerima dan pesan notifikasi wajib diisi.")
        return {
            "channel": self.channel_name,
            "recipient": recipient,
            "message": message,
            "sent_at": datetime.now(timezone.utc).isoformat(),
            "status": "sent",
        }


class EmailMockNotifier(INotifier):
    """Simulasi pengirim email untuk membuktikan pergantian implementasi DIP."""

    channel_name = "email_mock"

    def send(self, recipient: str, message: str) -> dict[str, Any]:
        if not recipient or not message:
            raise ValueError("Penerima dan pesan notifikasi wajib diisi.")
        return {
            "channel": self.channel_name,
            "recipient": recipient,
            "message": message,
            "sent_at": datetime.now(timezone.utc).isoformat(),
            "status": "sent",
        }
