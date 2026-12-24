"""Demo runnable pembuktian 5 prinsip SOLID pada LaundryKu (Materi 2)."""

from decimal import Decimal

from backend.solid.notifiers import EmailMockNotifier, INotifier, WhatsAppMockNotifier
from backend.solid.payment_methods import (
    PaymentMethod,
    PaymentResult,
    create_default_payment_methods,
)
from backend.solid.reports import CsvDataExporter, IDataExporter, IReportGenerator, ReportGenerator


class QrisPromoPayment(PaymentMethod):
    """Contoh perluasan OCP: menambah metode pembayaran baru tanpa menyentuh kode lama."""

    code = "QRIS_PROMO"

    def process(self, amount_due: Decimal, amount_paid: Decimal, reference_code=None) -> PaymentResult:
        self._validate_amount(amount_due, amount_paid)
        return PaymentResult(
            method_code=self.code,
            amount_due=amount_due,
            amount_paid=amount_paid,
            change_amount=amount_paid - amount_due,
            reference_code=reference_code or "QRIS-DEMO",
        )


def notify_customer(notifier: INotifier, recipient: str, message: str) -> dict:
    """Contoh DIP & polymorphism: menerima abstraksi INotifier."""
    return notifier.send(recipient, message)


def run_demo() -> None:
    print("=== DEMO SOLID LAUNDRYKU ===")

    # 1. OCP & LSP: semua PaymentMethod dipanggil seragam tanpa isinstance()
    registry = create_default_payment_methods()
    registry[QrisPromoPayment.code] = QrisPromoPayment()
    for code, handler in registry.items():
        res = handler.process(Decimal("20000"), Decimal("25000"))
        print(f"[OCP/LSP] {code}: tagihan={res.amount_due}, bayar={res.amount_paid}, kembali={res.change_amount}")

    # 2. ISP: pemisahan IReportGenerator dan IDataExporter
    exporter = CsvDataExporter()
    assert isinstance(exporter, IDataExporter)
    assert not isinstance(exporter, IReportGenerator)
    assert issubclass(ReportGenerator, IReportGenerator)
    assert not issubclass(ReportGenerator, IDataExporter)
    csv_out = exporter.export_csv(
        [{"layanan": "Cuci Komplit", "total": 12}],
        headers=["layanan", "total"],
    )
    print(f"[ISP] CsvDataExporter berhasil membuat CSV:\n{csv_out.strip()}")

    # 3. DIP: ganti implementasi notifier tanpa mengubah pemanggil
    wa_res = notify_customer(WhatsAppMockNotifier(), "081234567890", "Cucian siap diambil!")
    mail_res = notify_customer(EmailMockNotifier(), "pelanggan@laundryku.id", "Cucian siap diambil!")
    print(f"[DIP] WhatsApp -> {wa_res['channel']} ({wa_res['status']})")
    print(f"[DIP] Email    -> {mail_res['channel']} ({mail_res['status']})")

    # 4. SRP: OrderProcessor mengurus alur pesanan, ReportGenerator laporan, Repository DB
    print("[SRP] Tanggung jawab terpisah: OrderProcessor, ReportGenerator, CsvDataExporter, LaundryRepository.")


if __name__ == "__main__":
    run_demo()
