"""Pengujian otomatis untuk kelima prinsip SOLID dan polymorphism (Materi 2)."""

from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from backend.business_logic.exceptions import (
    BusinessRuleError,
    InvalidStatusTransitionError,
    PaymentError,
)
from backend.solid.notifiers import EmailMockNotifier, INotifier, WhatsAppMockNotifier
from backend.solid.order_processor import OrderProcessor
from backend.solid.payment_methods import (
    CashPayment,
    DigitalWalletPayment,
    PaymentMethod,
    PaymentResult,
    TransferPayment,
    create_default_payment_methods,
)
from backend.solid.reports import CsvDataExporter, IDataExporter, IReportGenerator, ReportGenerator


class _CustomQrisPayment(PaymentMethod):
    """Implementasi tambahan untuk membuktikan OCP tanpa mengubah OrderProcessor."""

    code = "QRIS"

    def process(self, amount_due: Decimal, amount_paid: Decimal, reference_code=None) -> PaymentResult:
        self._validate_amount(amount_due, amount_paid)
        return PaymentResult(
            method_code=self.code,
            amount_due=amount_due,
            amount_paid=amount_paid,
            change_amount=amount_paid - amount_due,
            reference_code=reference_code or "QRIS-TEST",
        )


def test_ocp_and_lsp_payment_substitutability() -> None:
    """Semua PaymentMethod dapat digantikan melalui pemanggil yang sama tanpa isinstance()."""
    registry = create_default_payment_methods()
    registry["QRIS"] = _CustomQrisPayment()

    assert set(registry.keys()) == {"TUNAI", "TRANSFER", "EWALLET", "QRIS"}

    for handler in registry.values():
        result = handler.process(Decimal("25000"), Decimal("30000"))
        assert isinstance(result, PaymentResult)
        assert result.amount_due == Decimal("25000")
        assert result.change_amount == Decimal("5000")

        with pytest.raises(PaymentError):
            handler.process(Decimal("25000"), Decimal("20000"))


def test_isp_report_and_exporter_are_separated() -> None:
    """ReportGenerator hanya implement IReportGenerator; CsvDataExporter hanya IDataExporter."""
    repo = MagicMock()
    generator = ReportGenerator(repo)
    exporter = CsvDataExporter()

    assert isinstance(generator, IReportGenerator)
    assert not isinstance(generator, IDataExporter)
    assert isinstance(exporter, IDataExporter)
    assert not isinstance(exporter, IReportGenerator)

    csv_text = exporter.export_csv(
        [{"name": "=DANGEROUS", "revenue": 15000}],
        headers=["name", "revenue"],
    )
    assert "'=DANGEROUS" in csv_text


def test_dip_notifier_dependency_injection() -> None:
    """OrderProcessor menerima INotifier lewat constructor dan dapat diganti."""
    fake_repo = MagicMock()
    fake_customer = SimpleNamespace(id=1, phone="081234567890")
    fake_service = SimpleNamespace(id=1, is_active=True, price_per_kg=Decimal("10000"))
    fake_order = SimpleNamespace(id=1, order_code="LDY-1", total_price=Decimal("20000"))
    fake_repo.get_customer_by_id.return_value = fake_customer
    fake_repo.get_service_by_id.return_value = fake_service
    fake_repo.create_order_with_item.return_value = fake_order

    for notifier in (WhatsAppMockNotifier(), EmailMockNotifier()):
        assert isinstance(notifier, INotifier)
        processor = OrderProcessor(repo=fake_repo, notifier=notifier)
        order = processor.create_order(1, 1, Decimal("2"), 1)
        assert order.total_price == Decimal("20000")
        assert processor.last_notification_result is not None
        assert processor.last_notification_result["channel"] == notifier.channel_name


def test_srp_order_processor_business_rules() -> None:
    """OrderProcessor menolak lompat status, batal bukan DITERIMA, dan SELESAI belum lunas."""
    fake_repo = MagicMock()
    order = SimpleNamespace(
        id=1,
        order_code="LDY-1",
        status="DITERIMA",
        payment=None,
        customer=SimpleNamespace(phone="081234567890"),
    )
    fake_repo.get_order_by_id.return_value = order
    processor = OrderProcessor(repo=fake_repo, notifier=WhatsAppMockNotifier())

    # Melompat dari DITERIMA langsung ke DISETRIKA harus ditolak
    with pytest.raises(InvalidStatusTransitionError):
        processor.transition_status(1, "DISETRIKA", 1)

    # Membatalkan pesanan yang sudah DICUCI harus ditolak
    order.status = "DICUCI"
    with pytest.raises(InvalidStatusTransitionError):
        processor.transition_status(1, "DIBATALKAN", 1)

    # Mengubah ke SELESAI tanpa pembayaran lunas harus ditolak
    order.status = "SIAP_DIAMBIL"
    with pytest.raises(BusinessRuleError):
        processor.transition_status(1, "SELESAI", 1)

    # Pembayaran metode baru via OCP registry berhasil tanpa ubah OrderProcessor
    order.total_price = Decimal("15000")
    fake_repo.get_payment_by_order_id.return_value = None
    fake_repo.create_payment.return_value = SimpleNamespace(method="QRIS", status="LUNAS")
    ext_processor = OrderProcessor(
        repo=fake_repo,
        notifier=EmailMockNotifier(),
        payment_methods={"QRIS": _CustomQrisPayment()},
    )
    pay = ext_processor.process_payment(1, "QRIS", Decimal("15000"), 1)
    assert pay.method == "QRIS"
    assert isinstance(CashPayment(), PaymentMethod)
    assert isinstance(TransferPayment(), PaymentMethod)
    assert isinstance(DigitalWalletPayment(), PaymentMethod)
