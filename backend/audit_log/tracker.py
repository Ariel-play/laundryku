"""Implementasi Audit Log dengan immutable namedtuple dan struktur koleksi Python (Materi 1)."""

from abc import ABC, abstractmethod
from collections import Counter, defaultdict, namedtuple
from datetime import datetime, timezone
import re
from typing import Any, Callable, Optional

# Struktur data immutable: nilai tidak bisa diubah setelah dibuat (aman untuk histori log)
LogEntry = namedtuple("LogEntry", ["ip_address", "endpoint", "status_code"])

# Regex untuk menyamarkan UUID token pelacakan agar tidak bocor ke audit log
_UUID_PATTERN = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
)


def redact_endpoint(path: str) -> str:
    """Menyamarkan token UUID pada URL sebelum disimpan ke log."""
    return _UUID_PATTERN.sub("[REDACTED]", path)


class ILogTracker(ABC):
    """Kontrak interface pencatat log aktivitas HTTP."""

    @abstractmethod
    def record_log(self, entry: LogEntry) -> None:
        """Mencatat satu entri log ke tracker."""

    @abstractmethod
    def get_frequency_by_status(self) -> dict[int, int]:
        """Mengembalikan jumlah request per kode status HTTP."""


class MemoryLogTracker(ILogTracker):
    """Tracker audit log di memori memakai Counter, defaultdict(list), dan set."""

    BASE_STATUSES = (200, 404, 500)

    def __init__(self, max_recent_entries: int = 200) -> None:
        # Counter efisien untuk menghitung frekuensi tiap kode status HTTP
        self._status_counts: Counter[int] = Counter({code: 0 for code in self.BASE_STATUSES})
        # defaultdict(list) mengelompokkan endpoint berdasarkan kode status
        self._endpoints_by_status: defaultdict[int, list[str]] = defaultdict(list)
        # set menyimpan IP unik tanpa duplikasi secara otomatis
        self._unique_ips: set[str] = set()
        self._recent_entries: list[dict[str, Any]] = []
        self._max_recent_entries = max_recent_entries
        self._total_requests = 0

    def record_log(self, entry: LogEntry) -> None:
        """Mencatat LogEntry immutable dengan sanitasi endpoint otomatis."""
        safe_endpoint = redact_endpoint(entry.endpoint)
        status_code = int(entry.status_code)
        safe_ip = entry.ip_address or "unknown"

        self._total_requests += 1
        self._status_counts[status_code] += 1
        if safe_endpoint not in self._endpoints_by_status[status_code]:
            self._endpoints_by_status[status_code].append(safe_endpoint)
        self._unique_ips.add(safe_ip)

        self._recent_entries.insert(
            0,
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "ip_address": safe_ip,
                "endpoint": safe_endpoint,
                "status_code": status_code,
            },
        )
        if len(self._recent_entries) > self._max_recent_entries:
            self._recent_entries.pop()

    def get_frequency_by_status(self) -> dict[int, int]:
        """Mengembalikan frekuensi status (selalu mencakup minimal 200, 404, 500)."""
        result = {code: self._status_counts.get(code, 0) for code in self.BASE_STATUSES}
        for code, count in sorted(self._status_counts.items()):
            result[code] = count
        return result

    def get_endpoints_by_status(self) -> dict[str, list[str]]:
        """Mengembalikan daftar endpoint per kode status (key string untuk JSON)."""
        all_codes = sorted(set(self.BASE_STATUSES) | set(self._endpoints_by_status.keys()))
        return {str(code): list(self._endpoints_by_status.get(code, [])) for code in all_codes}

    def get_unique_ip_count(self) -> int:
        """Mengembalikan jumlah alamat IP unik."""
        return len(self._unique_ips)

    def get_summary(self) -> dict[str, Any]:
        """Ringkasan lengkap untuk API dan halaman Audit Log."""
        freq = self.get_frequency_by_status()
        return {
            "total_requests": self._total_requests,
            "frequency_by_status": {str(k): v for k, v in freq.items()},
            "endpoints_by_status": self.get_endpoints_by_status(),
            "unique_ip_count": self.get_unique_ip_count(),
            "recent_entries": list(self._recent_entries[:50]),
        }

    def reset(self) -> None:
        """Mengosongkan data memori (dipakai untuk isolasi pengujian)."""
        self._status_counts = Counter({code: 0 for code in self.BASE_STATUSES})
        self._endpoints_by_status = defaultdict(list)
        self._unique_ips = set()
        self._recent_entries = []
        self._total_requests = 0


# Instance tracker memori bersama untuk middleware FastAPI
memory_log_tracker = MemoryLogTracker()

# Hook opsional untuk menyimpan log ke PostgreSQL (disambungkan pada Fase 4)
_db_log_sink: Optional[Callable[[dict[str, Any]], None]] = None


def set_db_log_sink(sink: Optional[Callable[[dict[str, Any]], None]]) -> None:
    """Mendaftarkan fungsi penyimpan audit log ke database."""
    global _db_log_sink
    _db_log_sink = sink


def persist_audit_event(payload: dict[str, Any]) -> None:
    """Meneruskan event audit ke sink database jika sudah terdaftar."""
    if _db_log_sink is not None:
        try:
            _db_log_sink(payload)
        except Exception:
            # Kegagalan penulisan audit log tidak boleh menghentikan layanan utama
            pass
