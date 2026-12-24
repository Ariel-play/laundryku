"""OrderProcessor menerapkan SRP, OCP, LSP, dan DIP untuk logika inti pesanan."""

from decimal import Decimal
from typing import Any, Callable, Optional

from backend.business_logic.exceptions import (
    BusinessRuleError,
    DataNotFoundError,
    InvalidStatusTransitionError,
    PaymentError,
)
from backend.data_access.repository import LaundryRepository
from backend.models.entities import ORDER_STATUS_FLOW, Order, Payment
from backend.solid.notifiers import INotifier
from backend.solid.payment_methods import PaymentMethod, create_default_payment_methods


class OrderProcessor:
    """Mengelola aturan inti pesanan tanpa mengurusi query SQL mentah atau ekspor laporan."""

    def __init__(
        self,
        repo: LaundryRepository,
        notifier: INotifier,
        payment_methods: Optional[dict[str, PaymentMethod]] = None,
        notify_wrapper: Optional[Callable[[str, str], dict[str, Any]]] = None,
    ) -> None:
        self.repo = repo
        self.notifier = notifier
        self.payment_methods = payment_methods or create_default_payment_methods()
        self._notify_wrapper = notify_wrapper
        self.last_notification_result: Optional[dict[str, Any]] = None

    def _calculate_total(self, price_per_kg: Decimal, weight_kg: Decimal) -> Decimal:
        """Total harga selalu dihitung di backend agar tidak bisa dimanipulasi klien."""
        weight = Decimal(str(weight_kg))
        if weight < Decimal("0.5") or weight > Decimal("50"):
            raise BusinessRuleError("Berat cucian harus di antara 0,5 kg hingga 50 kg.")
        return (Decimal(str(price_per_kg)) * weight).quantize(Decimal("0.01"))

    def create_order(
        self,
        customer_id: int,
        service_id: int,
        weight_kg: Decimal,
        created_by_user_id: int,
        notes: str = "",
    ) -> Order:
        customer = self.repo.get_customer_by_id(customer_id)
        if not customer:
            raise DataNotFoundError("Pelanggan tidak ditemukan.")
        service = self.repo.get_service_by_id(service_id)
        if not service or not service.is_active:
            raise DataNotFoundError("Layanan tidak ditemukan atau sedang nonaktif.")
        if len(notes.strip()) > 200:
            raise BusinessRuleError("Catatan maksimal 200 karakter.")

        unit_price = Decimal(str(service.price_per_kg)).quantize(Decimal("0.01"))
        subtotal = self._calculate_total(unit_price, Decimal(str(weight_kg)))

        order = self.repo.create_order_with_item(
            customer_id=customer.id,
            created_by_user_id=created_by_user_id,
            service_id=service.id,
            weight_kg=Decimal(str(weight_kg)).quantize(Decimal("0.01")),
            unit_price=unit_price,
            subtotal=subtotal,
            notes=notes,
        )
        self._dispatch_notification(
            customer.phone,
            f"Pesanan {order.order_code} diterima. Total: Rp{order.total_price:,.0f}.",
        )
        return order

    def transition_status(
        self, order_id: int, new_status: str, changed_by_user_id: int, note: str = ""
    ) -> Order:
        order = self.repo.get_order_by_id(order_id)
        if not order:
            raise DataNotFoundError("Pesanan tidak ditemukan.")

        target = new_status.strip().upper()
        current = order.status

        if target == "DIBATALKAN":
            if current != "DITERIMA":
                raise InvalidStatusTransitionError(
                    "Pesanan hanya dapat dibatalkan saat masih berstatus DITERIMA."
                )
            updated = self.repo.update_order_status(order, target, changed_by_user_id, note)
            self._dispatch_notification(
                order.customer.phone,
                f"Pesanan {order.order_code} telah dibatalkan.",
            )
            return updated

        if target not in ORDER_STATUS_FLOW:
            raise InvalidStatusTransitionError(f"Status '{target}' tidak dikenal.")
        if current == "DIBATALKAN":
            raise InvalidStatusTransitionError("Pesanan yang dibatalkan tidak dapat diproses lagi.")
        if current == "SELESAI":
            raise InvalidStatusTransitionError("Pesanan yang sudah SELESAI tidak dapat diubah.")

        current_idx = ORDER_STATUS_FLOW.index(current)
        target_idx = ORDER_STATUS_FLOW.index(target)
        # Tidak boleh melompat atau mundur — hanya tepat +1 langkah berikutnya
        if target_idx != current_idx + 1:
            expected = ORDER_STATUS_FLOW[current_idx + 1]
            raise InvalidStatusTransitionError(
                f"Transisi status tidak valid: dari {current} harus ke {expected}, bukan {target}."
            )

        if target == "SELESAI":
            if not order.payment or order.payment.status != "LUNAS":
                raise BusinessRuleError("Pesanan hanya bisa diubah ke SELESAI jika sudah lunas.")

        updated = self.repo.update_order_status(order, target, changed_by_user_id, note)
        self._dispatch_notification(
            order.customer.phone,
            f"Status pesanan {order.order_code} sekarang: {target}.",
        )
        return updated

    def process_payment(
        self,
        order_id: int,
        method_code: str,
        amount_paid: Decimal,
        processed_by_user_id: int,
        reference_code: Optional[str] = None,
    ) -> Payment:
        order = self.repo.get_order_by_id(order_id)
        if not order:
            raise DataNotFoundError("Pesanan tidak ditemukan.")
        if order.status == "DIBATALKAN":
            raise PaymentError("Pesanan yang dibatalkan tidak dapat dibayar.")
        if self.repo.get_payment_by_order_id(order.id) is not None:
            raise PaymentError("Pesanan ini sudah dibayar (tidak boleh bayar dua kali).")

        code = method_code.strip().upper()
        handler = self.payment_methods.get(code)
        if handler is None:
            supported = ", ".join(sorted(self.payment_methods.keys()))
            raise PaymentError(f"Metode pembayaran '{code}' tidak didukung. Pilih: {supported}.")

        # Polymorphism murni (LSP): tanpa isinstance()
        result = handler.process(
            amount_due=Decimal(str(order.total_price)),
            amount_paid=Decimal(str(amount_paid)),
            reference_code=reference_code,
        )
        payment = self.repo.create_payment(
            order_id=order.id,
            processed_by_user_id=processed_by_user_id,
            method=result.method_code,
            amount_due=result.amount_due,
            amount_paid=result.amount_paid,
            change_amount=result.change_amount,
            reference_code=result.reference_code,
        )
        self._dispatch_notification(
            order.customer.phone,
            f"Pembayaran {order.order_code} via {result.method_code} sebesar Rp{result.amount_due:,.0f} lunas.",
        )
        return payment

    def _dispatch_notification(self, recipient: str, message: str) -> None:
        if self._notify_wrapper is not None:
            self.last_notification_result = self._notify_wrapper(recipient, message)
        else:
            self.last_notification_result = self.notifier.send(recipient, message)
