"""Service penghubung AI Evaluator, RetryRunner, dan notifikasi dengan fallback."""

from datetime import datetime, timezone
from typing import Any, Callable, Optional

from backend.ai_evaluator.evaluator import (
    GradingSummary,
    IAIEvaluator,
    MockAIEvaluator,
    RuleBasedEvaluator,
)
from backend.api.config import get_settings
from backend.retry_fallback.runner import (
    RetryOutcome,
    RetryRunner,
    TransientServiceError,
    simulation_state,
)
from backend.solid.notifiers import INotifier


class ReviewEvaluationService:
    """Mengevaluasi ulasan memakai IAIEvaluator via DIP + retry/backoff + fallback."""

    def __init__(
        self,
        evaluator: Optional[IAIEvaluator] = None,
        fallback_evaluator: Optional[IAIEvaluator] = None,
        retry_runner: Optional[RetryRunner] = None,
        simulate_failure_flag: Optional[Callable[[], bool]] = None,
    ) -> None:
        self.evaluator = evaluator or MockAIEvaluator()
        self.fallback_evaluator = fallback_evaluator or RuleBasedEvaluator()
        self.retry_runner = retry_runner or RetryRunner()
        self._simulate_failure_flag = simulate_failure_flag

    def _should_simulate_failure(self) -> bool:
        if self._simulate_failure_flag is not None:
            return self._simulate_failure_flag()
        settings = get_settings()
        return settings.is_development and (
            settings.ai_simulate_failure or simulation_state.ai_simulate_failure
        )

    def evaluate(self, comment: str) -> tuple[GradingSummary, RetryOutcome[GradingSummary], str]:
        """Mengembalikan (GradingSummary, RetryOutcome, nama_evaluator_aktif)."""

        def _primary() -> GradingSummary:
            if self._should_simulate_failure():
                raise TransientServiceError("HTTP 503: Layanan AI simulasi sedang sibuk.")
            raw = self.evaluator.evaluate(comment)
            # Pastikan hasil sesuai skema Pydantic meski implementasi custom mengembalikan dict
            return GradingSummary.model_validate(raw)

        def _fallback() -> GradingSummary:
            raw = self.fallback_evaluator.evaluate(comment)
            validated = GradingSummary.model_validate(raw)
            return GradingSummary(
                grade=validated.grade,
                similarity_score=validated.similarity_score,
                notes=f"[Fallback Lokal] {validated.notes}",
            )

        outcome = self.retry_runner.run_with_fallback(
            service_name="ai_evaluator",
            primary_fn=_primary,
            fallback_fn=_fallback,
        )
        evaluator_name = (
            self.fallback_evaluator.evaluator_name
            if outcome.fallback_used
            else self.evaluator.evaluator_name
        )
        return outcome.value, outcome, evaluator_name


def build_resilient_notifier(
    notifier: INotifier,
    retry_runner: Optional[RetryRunner] = None,
) -> Callable[[str, str], dict[str, Any]]:
    """Membungkus INotifier dengan mekanisme retry/backoff 1-2-4 dtk & fallback lokal."""
    runner = retry_runner or RetryRunner()

    def _send(recipient: str, message: str) -> dict[str, Any]:
        settings = get_settings()
        should_fail = settings.is_development and (
            settings.notifier_simulate_failure or simulation_state.notifier_simulate_failure
        )

        def _primary() -> dict[str, Any]:
            if should_fail:
                raise TransientServiceError("HTTP 503: Gateway notifikasi tidak merespons.")
            return notifier.send(recipient, message)

        def _fallback() -> dict[str, Any]:
            return {
                "channel": "local_queue_fallback",
                "recipient": recipient,
                "message": message,
                "sent_at": datetime.now(timezone.utc).isoformat(),
                "status": "queued_fallback",
            }

        outcome = runner.run_with_fallback(
            service_name="notification",
            primary_fn=_primary,
            fallback_fn=_fallback,
        )
        payload = dict(outcome.value)
        payload["source"] = outcome.source
        payload["attempts"] = outcome.attempts
        return payload

    return _send
