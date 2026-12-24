"""Pengujian unit dan integrasi untuk modul Audit Log (Materi 1)."""

import pytest
from fastapi.testclient import TestClient

from backend.audit_log.tracker import (
    ILogTracker,
    LogEntry,
    MemoryLogTracker,
    memory_log_tracker,
    redact_endpoint,
)
from backend.main import app


def test_log_entry_is_immutable() -> None:
    """LogEntry memakai namedtuple sehingga field tidak dapat diubah."""
    entry = LogEntry(ip_address="127.0.0.1", endpoint="/health", status_code=200)
    assert entry.ip_address == "127.0.0.1"
    assert entry.endpoint == "/health"
    assert entry.status_code == 200
    with pytest.raises(AttributeError):
        entry.status_code = 404  # type: ignore[misc]


def test_memory_tracker_implements_interface_and_collections() -> None:
    """MemoryLogTracker memenuhi kontrak ILogTracker dengan Counter, defaultdict, dan set."""
    tracker = MemoryLogTracker()
    assert isinstance(tracker, ILogTracker)

    tracker.record_log(LogEntry("10.0.0.1", "/health", 200))
    tracker.record_log(LogEntry("10.0.0.1", "/health", 200))
    tracker.record_log(LogEntry("10.0.0.2", "/tidak-ada", 404))
    tracker.record_log(LogEntry("10.0.0.3", "/api/dev/trigger-500", 500))

    freq = tracker.get_frequency_by_status()
    assert freq[200] == 2
    assert freq[404] == 1
    assert freq[500] == 1

    summary = tracker.get_summary()
    assert summary["total_requests"] == 4
    assert summary["unique_ip_count"] == 3
    assert "/health" in summary["endpoints_by_status"]["200"]
    assert "/tidak-ada" in summary["endpoints_by_status"]["404"]
    assert "/api/dev/trigger-500" in summary["endpoints_by_status"]["500"]


def test_redact_endpoint_hides_uuid_token() -> None:
    """Token UUID pada URL harus disamarkan sebelum disimpan ke log."""
    raw = "/api/public/track/550e8400-e29b-41d4-a716-446655440000"
    assert redact_endpoint(raw) == "/api/public/track/[REDACTED]"


def test_audit_middleware_records_200_404_and_500() -> None:
    """Middleware FastAPI mencatat status 200, 404, dan 500 serta melindungi endpoint admin."""
    memory_log_tracker.reset()
    client = TestClient(app, raise_server_exceptions=False)

    r_ok = client.get("/health")
    assert r_ok.status_code == 200

    r_not_found = client.get("/endpoint-tidak-ada")
    assert r_not_found.status_code == 404

    r_err = client.get("/api/dev/trigger-500")
    assert r_err.status_code == 500
    assert "RuntimeError" not in r_err.text
    assert "Simulasi error 500" not in r_err.text

    # Tanpa token Admin, endpoint audit log harus menolak (401)
    r_unauth = client.get("/api/audit-logs/summary")
    assert r_unauth.status_code == 401

    data = memory_log_tracker.get_summary()
    assert data["frequency_by_status"]["200"] >= 1
    assert data["frequency_by_status"]["404"] >= 1
    assert data["frequency_by_status"]["500"] >= 1
    assert data["unique_ip_count"] >= 1
    assert "/api/dev/trigger-500" in data["endpoints_by_status"]["500"]
