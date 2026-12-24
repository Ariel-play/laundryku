"""Implementasi metode pembayaran berbasis OCP dan LSP (Materi 2)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from backend.business_logic.exceptions import PaymentError


@dataclass(frozen=True)
class PaymentResult:
    """Hasil pembayaran terstandar yang dikembalikan semua implementasi PaymentMethod."""

    method_code: str
    amount_due: Decimal
    amount_paid: Decimal
    change_amount: Decimal
    reference_code: Optional[str]


class PaymentMethod(ABC):
    """Abstraksi metode pembayaran (OCP: tambah metode baru tanpa ubah logika utama)."""

    code: str

    @abstractmethod
    def process(
        self,
        amount_due: Decimal,
        amount_paid: Decimal,
        reference_code: Optional[str] = None,
    ) -> PaymentResult:
        """Memproses pembayaran dan mengembalikan PaymentResult tervalidasi."""

    def _validate_amount(self, amount_due: Decimal, amount_paid: Decimal) -> None:
        if amount_due <= 0:
            raise PaymentError("Total tagihan harus lebih besar dari nol.")
        if amount_paid < amount_due:
            raise PaymentError("Nominal pembayaran tidak boleh kurang dari total tagihan.")


class CashPayment(PaymentMethod):
    """Pembayaran tunai — mendukung kembalian."""

    code = "TUNAI"

    def process(
        self,
        amount_due: Decimal,
        amount_paid: Decimal,
        reference_code: Optional[str] = None,
    ) -> PaymentResult:
        due = Decimal(str(amount_due)).quantize(Decimal("0.01"))
        paid = Decimal(str(amount_paid)).quantize(Decimal("0.01"))
        self._validate_amount(due, paid)
        change = (paid - due).quantize(Decimal("0.01"))
        return PaymentResult(
            method_code=self.code,
            amount_due=due,
            amount_paid=paid,
            change_amount=change,
            reference_code=None,
        )


class TransferPayment(PaymentMethod):
    """Pembayaran transfer bank — menghasilkan kode referensi bila belum ada."""

    code = "TRANSFER"

    def process(
        self,
        amount_due: Decimal,
        amount_paid: Decimal,
        reference_code: Optional[str] = None,
    ) -> PaymentResult:
        due = Decimal(str(amount_due)).quantize(Decimal("0.01"))
        paid = Decimal(str(amount_paid)).quantize(Decimal("0.01"))
        self._validate_amount(due, paid)
        ref = (reference_code or "TRF-AUTO").strip()[:64]
        return PaymentResult(
            method_code=self.code,
            amount_due=due,
            amount_paid=paid,
            change_amount=(paid - due).quantize(Decimal("0.01")),
            reference_code=ref,
        )


class DigitalWalletPayment(PaymentMethod):
    """Perluasan OCP: pembayaran dompet digital tanpa mengubah OrderProcessor."""

    code = "EWALLET"

    def process(
        self,
        amount_due: Decimal,
        amount_paid: Decimal,
        reference_code: Optional[str] = None,
    ) -> PaymentResult:
        due = Decimal(str(amount_due)).quantize(Decimal("0.01"))
        paid = Decimal(str(amount_paid)).quantize(Decimal("0.01"))
        self._validate_amount(due, paid)
        ref = (reference_code or "EW-AUTO").strip()[:64]
        return PaymentResult(
            method_code=self.code,
            amount_due=due,
            amount_paid=paid,
            change_amount=(paid - due).quantize(Decimal("0.01")),
            reference_code=ref,
        )


def create_default_payment_methods() -> dict[str, PaymentMethod]:
    """Registry polymorphism metode pembayaran — pemanggil tidak memakai isinstance()."""
    methods: list[PaymentMethod] = [
        CashPayment(),
        TransferPayment(),
        DigitalWalletPayment(),
    ]
    return {method.code: method for method in methods}
