"""Pengujian otomatis AI Evaluator (Materi 7) dan Retry/Backoff/Fallback (Materi 8)."""

import json
from pathlib import Path
from unittest.mock import MagicMock

from pydantic import ValidationError
import pytest

from backend.ai_evaluator.evaluator import (
    GradingSummary,
    IAIEvaluator,
    MockAIEvaluator,
    RuleBasedEvaluator,
)
from backend.ai_evaluator.service import ReviewEvaluationService, build_resilient_notifier
from backend.retry_fallback.runner import RetryRunner, TransientServiceError
from backend.solid.notifiers import WhatsAppMockNotifier


class _InvalidOutputEvaluator(IAIEvaluator):
    evaluator_name = "InvalidEvaluator"

    def evaluate(self, comment: str) -> GradingSummary:
        # Sengaja mengembalikan grade tidak sah agar ditolak Pydantic
        return {"grade": "Z", "similarity_score": 1.5, "notes": "invalid"}  # type: ignore[return-value]


def test_mock_ai_evaluator_valid_schema() -> None:
    evaluator = MockAIEvaluator()
    result = evaluator.evaluate("Layanan sangat bersih, wangi, rapi, cepat, dan ramah!")
    assert isinstance(result, GradingSummary)
    assert result.grade == "A"
    assert result.similarity_score == 1.0


def test_rule_based_evaluator_swappable() -> None:
    service = ReviewEvaluationService(evaluator=RuleBasedEvaluator())
    result, outcome, name = service.evaluate("Hasil bagus, sangat puas dan rapi, rekomendasi!")
    assert result.grade in ("A", "B")
    assert outcome.source == "primary"
    assert name == "RuleBasedEvaluator"


def test_invalid_ai_output_rejected_without_retry(tmp_path: Path) -> None:
    sleeps: list[float] = []
    runner = RetryRunner(log_path=tmp_path / "retry.jsonl", sleep_fn=sleeps.append)
    service = ReviewEvaluationService(evaluator=_InvalidOutputEvaluator(), retry_runner=runner)

    with pytest.raises(ValidationError):
        service.evaluate("Tes validasi output")
    # Error validasi tidak boleh memicu sleep / retry
    assert sleeps == []


def test_retry_scenario_1_first_attempt_success(tmp_path: Path) -> None:
    sleeps: list[float] = []
    log_file = tmp_path / "retry.jsonl"
    runner = RetryRunner(log_path=log_file, sleep_fn=sleeps.append)

    outcome = runner.run_with_fallback("ai_evaluator", lambda: "ok", lambda: "fb")
    assert outcome.value == "ok"
    assert outcome.source == "primary"
    assert outcome.attempts == 1
    assert outcome.fallback_used is False
    assert sleeps == []

    lines = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()]
    assert lines[0]["status"] == "success"
    assert lines[0]["fallback_used"] is False


def test_retry_scenario_2_transient_then_success(tmp_path: Path) -> None:
    sleeps: list[float] = []
    runner = RetryRunner(log_path=tmp_path / "retry.jsonl", sleep_fn=sleeps.append)
    state = {"calls": 0}

    def flaky():
        state["calls"] += 1
        if state["calls"] < 3:
            raise ConnectionError("Koneksi terputus sementara")
        return "pulih"

    outcome = runner.run_with_fallback("notification", flaky, lambda: "fb")
    assert outcome.value == "pulih"
    assert outcome.attempts == 3
    assert outcome.source == "primary"
    assert sleeps == [1.0, 2.0]


def test_retry_scenario_3_and_4_exhausted_then_fallback(tmp_path: Path) -> None:
    sleeps: list[float] = []
    log_file = tmp_path / "retry.jsonl"
    runner = RetryRunner(log_path=log_file, sleep_fn=sleeps.append)

    def always_fail():
        raise TransientServiceError("HTTP 503 Service Unavailable")

    service = ReviewEvaluationService(
        evaluator=MockAIEvaluator(),
        retry_runner=RetryRunner(log_path=log_file, sleep_fn=sleeps.append),
        simulate_failure_flag=lambda: True,
    )
    summary, outcome, name = service.evaluate("Cucian bersih dan wangi sekali.")

    # 1 percobaan awal + 3 retry = 4 total; jeda 1, 2, 4 detik
    assert outcome.attempts == 4
    assert sleeps == [1.0, 2.0, 4.0]
    assert outcome.fallback_used is True
    assert outcome.source == "fallback"
    assert name == "RuleBasedEvaluator"
    assert isinstance(summary, GradingSummary)
    assert "[Fallback Lokal]" in summary.notes

    # Pastikan log JSONL memiliki seluruh field wajib
    logs = [json.loads(line) for line in log_file.read_text(encoding="utf-8").splitlines()]
    assert len(logs) == 5  # 4 kegagalan sementara + 1 fallback sukses
    assert logs[-1]["fallback_used"] is True
    assert logs[-1]["service_name"] == "ai_evaluator"
    assert "timestamp" in logs[-1]
    assert "error" in logs[-1]


def test_resilient_notifier_wrapper_uses_retry_runner(tmp_path: Path) -> None:
    sleeps: list[float] = []
    failing_notifier = MagicMock(spec=WhatsAppMockNotifier)
    failing_notifier.send.side_effect = TimeoutError("Gateway timeout")
    runner = RetryRunner(log_path=tmp_path / "retry.jsonl", sleep_fn=sleeps.append)

    send_fn = build_resilient_notifier(failing_notifier, retry_runner=runner)
    result = send_fn("081234567890", "Pesanan selesai")

    assert result["source"] == "fallback"
    assert result["attempts"] == 4
    assert result["channel"] == "local_queue_fallback"
    assert sleeps == [1.0, 2.0, 4.0]
