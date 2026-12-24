"""Mekanisme Retry, Exponential Backoff (1, 2, 4 detik), Fallback, dan Log JSONL (Materi 8)."""

import json
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Generic, Optional, TypeVar

from pydantic import ValidationError

T = TypeVar("T")

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_LOG_PATH = ROOT_DIR / "logs" / "retry_fallback.jsonl"


class TransientServiceError(Exception):
    """Error sementara (mis. HTTP 503) yang boleh di-retry."""


# Error sementara yang memicu retry (error validasi tidak termasuk!)
RETRYABLE_EXCEPTIONS = (TimeoutError, ConnectionError, TransientServiceError)


@dataclass(frozen=True)
class RetryOutcome(Generic[T]):
    """Hasil eksekusi RetryRunner yang menyertakan penanda sumber dan jumlah percobaan."""

    value: T
    source: str  # "primary" atau "fallback"
    attempts: int
    fallback_used: bool
    last_error: Optional[str]


class SimulationState:
    """Toggle simulasi kegagalan di memori untuk demo Admin/Development."""

    def __init__(self) -> None:
        self.ai_simulate_failure: bool = False
        self.notifier_simulate_failure: bool = False

    def snapshot(self) -> dict[str, bool]:
        return {
            "ai_simulate_failure": self.ai_simulate_failure,
            "notifier_simulate_failure": self.notifier_simulate_failure,
        }


simulation_state = SimulationState()


class RetryRunner:
    """Menjalankan fungsi dengan 1 percobaan awal + maksimal 3 retry (jeda 1, 2, 4 dtk)."""

    def __init__(
        self,
        max_retries: int = 3,
        backoff_seconds: tuple[float, ...] = (1.0, 2.0, 4.0),
        log_path: Path = DEFAULT_LOG_PATH,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.log_path = log_path
        self.sleep_fn = sleep_fn

    def _write_jsonl(
        self,
        service_name: str,
        attempt: int,
        status: str,
        error: Optional[str],
        fallback_used: bool,
    ) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "service_name": service_name,
            "attempt": attempt,
            "status": status,
            "error": error,
            "fallback_used": fallback_used,
        }
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def run_with_fallback(
        self,
        service_name: str,
        primary_fn: Callable[[], T],
        fallback_fn: Callable[[], T],
    ) -> RetryOutcome[T]:
        total_attempts = 1 + self.max_retries
        last_error: Optional[str] = None

        for attempt in range(1, total_attempts + 1):
            try:
                value = primary_fn()
                self._write_jsonl(service_name, attempt, "success", None, False)
                return RetryOutcome(
                    value=value,
                    source="primary",
                    attempts=attempt,
                    fallback_used=False,
                    last_error=None,
                )
            except (ValidationError, ValueError) as exc:
                # Error validasi tidak boleh di-retry — langsung lempar ke pemanggil
                self._write_jsonl(
                    service_name,
                    attempt,
                    "validation_error_no_retry",
                    str(exc)[:200],
                    False,
                )
                raise
            except RETRYABLE_EXCEPTIONS as exc:
                last_error = f"{exc.__class__.__name__}: {exc}"
                self._write_jsonl(service_name, attempt, "retryable_failure", last_error, False)
                if attempt < total_attempts:
                    delay_idx = min(attempt - 1, len(self.backoff_seconds) - 1)
                    self.sleep_fn(self.backoff_seconds[delay_idx])

        # Seluruh retry habis → jalankan fallback lokal agar aplikasi tetap berjalan
        fallback_value = fallback_fn()
        self._write_jsonl(service_name, total_attempts, "fallback_success", last_error, True)
        return RetryOutcome(
            value=fallback_value,
            source="fallback",
            attempts=total_attempts,
            fallback_used=True,
            last_error=last_error,
        )


def read_recent_retry_logs(limit: int = 30, log_path: Path = DEFAULT_LOG_PATH) -> list[dict[str, Any]]:
    """Membaca baris JSONL terakhir untuk ditampilkan di halaman Audit Log Admin."""
    if not log_path.exists():
        return []
    try:
        lines = log_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    items: list[dict[str, Any]] = []
    for raw in reversed(lines[-limit:]):
        try:
            items.append(json.loads(raw))
        except json.JSONDecodeError:
            continue
    return items
