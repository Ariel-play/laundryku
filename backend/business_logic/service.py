"""Lapisan Business Logic: seluruh aturan domain, autentikasi, dan orkestrasi layanan."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import re
from typing import Any, Callable, Optional
import uuid

from backend.api.security import create_access_token, hash_password, verify_password
from backend.business_logic.exceptions import (
    AuthenticationError,
    BusinessRuleError,
    DataNotFoundError,
    DuplicateDataError,
    RateLimitError,
)
from backend.data_access.repository import LaundryRepository
from backend.models.entities import Customer, Order, Payment, Review, Service, User
from backend.solid.notifiers import INotifier, WhatsAppMockNotifier
from backend.solid.order_processor import OrderProcessor
from backend.solid.reports import CsvDataExporter, IDataExporter, IReportGenerator, ReportGenerator

PHONE_PATTERN = re.compile(r"^[0-9]{10,13}$")


class LoginRateLimiter:
    """Pembatas percobaan login gagal di memori (mitigasi brute force)."""

    def __init__(self, max_attempts: int = 5, window_seconds: int = 300) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._failures: defaultdict[str, list[datetime]] = defaultdict(list)

    def _prune(self, key: str) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(seconds=self.window_seconds)
        self._failures[key] = [ts for ts in self._failures[key] if ts > cutoff]

    def check(self, key: str) -> None:
        self._prune(key)
        if len(self._failures[key]) >= self.max_attempts:
            raise RateLimitError(
                "Terlalu banyak percobaan login gagal. Coba lagi beberapa menit kemudian."
            )

    def record_failure(self, key: str) -> None:
        self._prune(key)
        self._failures[key].append(datetime.now(timezone.utc))

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)


login_rate_limiter = LoginRateLimiter()


class LaundryService:
    """Service utama yang dipakai oleh lapisan Presentation (routes.py)."""

    def __init__(
        self,
        repo: LaundryRepository,
        notifier: Optional[INotifier] = None,
        report_generator: Optional[IReportGenerator] = None,
        data_exporter: Optional[IDataExporter] = None,
        notify_wrapper: Optional[Callable[[str, str], dict[str, Any]]] = None,
        ws_publisher: Optional[Callable[[dict[str, Any]], None]] = None,
    ) -> None:
        self.repo = repo
        self.notifier = notifier or WhatsAppMockNotifier()
        self.order_processor = OrderProcessor(
            repo=repo,
            notifier=self.notifier,
            notify_wrapper=notify_wrapper,
        )
        self.report_generator = report_generator or ReportGenerator(repo)
        self.data_exporter = data_exporter or CsvDataExporter()
        self._ws_publisher = ws_publisher

    # ===================== AUTH =====================
    def login(self, username: str, password: str, client_ip: str = "unknown") -> dict[str, Any]:
        limiter_key = f"{client_ip}:{username.strip().lower()}"
        login_rate_limiter.check(limiter_key)

        user = self.repo.get_user_by_username(username)
        if not user or not verify_password(password, user.password_hash):
            login_rate_limiter.record_failure(limiter_key)
            raise AuthenticationError("Username atau password salah.")
        if not user.is_active:
            raise AuthenticationError("Akun Anda sedang dinonaktifkan oleh Admin.")

        login_rate_limiter.reset(limiter_key)
        token = create_access_token(user_id=user.id, role=user.role, username=user.username)
        return {"access_token": token, "token_type": "bearer", "user": user}

    # ===================== USERS =====================
    def list_users(
        self, search: str = "", role: str = "", page: int = 1, page_size: int = 10
    ) -> tuple[list[User], int]:
        return self.repo.list_users(search=search, role=role, page=page, page_size=page_size)

    def get_user(self, user_id: int) -> User:
        user = self.repo.get_user_by_id(user_id)
        if not user:
            raise DataNotFoundError("User tidak ditemukan.")
        return user

    def create_user(
        self, full_name: str, username: str, email: str, password: str, role: str
    ) -> User:
        if len(full_name.strip()) < 3:
            raise BusinessRuleError("Nama lengkap minimal 3 karakter.")
        if len(username.strip()) < 3:
            raise BusinessRuleError("Username minimal 3 karakter.")
        if len(password) < 6:
            raise BusinessRuleError("Password minimal 6 karakter.")
        role_upper = role.strip().upper()
        if role_upper not in ("ADMIN", "KASIR"):
            raise BusinessRuleError("Peran user hanya boleh ADMIN atau KASIR.")
        if self.repo.get_user_by_username(username):
            raise DuplicateDataError("Username sudah terdaftar.")
        if self.repo.get_user_by_email(email):
            raise DuplicateDataError("Email sudah terdaftar.")
        return self.repo.create_user(
            full_name=full_name,
            username=username,
            email=email,
            password_hash=hash_password(password),
            role=role_upper,
        )

    def update_user(
        self,
        user_id: int,
        full_name: Optional[str] = None,
        email: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        password: Optional[str] = None,
    ) -> User:
        user = self.get_user(user_id)
        fields: dict[str, Any] = {}
        if full_name is not None:
            if len(full_name.strip()) < 3:
                raise BusinessRuleError("Nama lengkap minimal 3 karakter.")
            fields["full_name"] = full_name.strip()
        if email is not None:
            existing = self.repo.get_user_by_email(email)
            if existing and existing.id != user.id:
                raise DuplicateDataError("Email sudah digunakan user lain.")
            fields["email"] = email.strip().lower()
        if role is not None:
            role_upper = role.strip().upper()
            if role_upper not in ("ADMIN", "KASIR"):
                raise BusinessRuleError("Peran user hanya boleh ADMIN atau KASIR.")
            fields["role"] = role_upper
        if is_active is not None:
            fields["is_active"] = is_active
        if password:
            if len(password) < 6:
                raise BusinessRuleError("Password minimal 6 karakter.")
            fields["password_hash"] = hash_password(password)
        return self.repo.update_user(user, **fields)

    def delete_user(self, user_id: int, actor_id: int) -> None:
        if user_id == actor_id:
            raise BusinessRuleError("Anda tidak dapat menghapus akun Anda sendiri.")
        user = self.get_user(user_id)
        if user.created_orders or user.processed_payments:
            raise BusinessRuleError(
                "User sudah memiliki riwayat transaksi; nonaktifkan akun sebagai gantinya."
            )
        self.repo.delete_user(user)

    # ===================== CUSTOMERS =====================
    def _validate_customer_fields(self, name: str, phone: str) -> None:
        if len(name.strip()) < 3:
            raise BusinessRuleError("Nama pelanggan minimal 3 karakter.")
        if not PHONE_PATTERN.fullmatch(phone.strip()):
            raise BusinessRuleError("Nomor HP harus berupa angka 10 hingga 13 digit.")

    def list_customers(
        self, search: str = "", page: int = 1, page_size: int = 10
    ) -> tuple[list[Customer], int]:
        return self.repo.list_customers(search=search, page=page, page_size=page_size)

    def get_customer_detail(self, customer_id: int) -> dict[str, Any]:
        customer = self.repo.get_customer_by_id(customer_id)
        if not customer:
            raise DataNotFoundError("Pelanggan tidak ditemukan.")
        orders = self.repo.get_customer_orders(customer_id)
        return {"customer": customer, "orders": orders}

    def create_customer(self, name: str, phone: str, address: str = "") -> Customer:
        self._validate_customer_fields(name, phone)
        if self.repo.get_customer_by_phone(phone):
            raise DuplicateDataError("Nomor HP pelanggan sudah terdaftar.")
        return self.repo.create_customer(name=name, phone=phone, address=address)

    def update_customer(
        self,
        customer_id: int,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        address: Optional[str] = None,
    ) -> Customer:
        customer = self.repo.get_customer_by_id(customer_id)
        if not customer:
            raise DataNotFoundError("Pelanggan tidak ditemukan.")
        new_name = name if name is not None else customer.name
        new_phone = phone if phone is not None else customer.phone
        self._validate_customer_fields(new_name, new_phone)
        existing = self.repo.get_customer_by_phone(new_phone)
        if existing and existing.id != customer.id:
            raise DuplicateDataError("Nomor HP sudah dipakai pelanggan lain.")
        return self.repo.update_customer(
            customer,
            name=new_name.strip(),
            phone=new_phone.strip(),
            address=address.strip() if address is not None else None,
        )

    def delete_customer(self, customer_id: int) -> None:
        customer = self.repo.get_customer_by_id(customer_id)
        if not customer:
            raise DataNotFoundError("Pelanggan tidak ditemukan.")
        if self.repo.get_customer_orders(customer_id):
            raise BusinessRuleError("Pelanggan masih memiliki pesanan dan tidak dapat dihapus.")
        self.repo.delete_customer(customer)

    # ===================== SERVICES =====================
    def list_services(
        self, search: str = "", active_only: bool = False, page: int = 1, page_size: int = 50
    ) -> tuple[list[Service], int]:
        return self.repo.list_services(
            search=search, active_only=active_only, page=page, page_size=page_size
        )

    def get_service(self, service_id: int) -> Service:
        service = self.repo.get_service_by_id(service_id)
        if not service:
            raise DataNotFoundError("Layanan tidak ditemukan.")
        return service

    def create_service(
        self, name: str, description: str, price_per_kg: Decimal, estimated_hours: int
    ) -> Service:
        if len(name.strip()) < 3:
            raise BusinessRuleError("Nama layanan minimal 3 karakter.")
        if Decimal(str(price_per_kg)) <= 0:
            raise BusinessRuleError("Harga per kg harus lebih dari nol.")
        if estimated_hours <= 0:
            raise BusinessRuleError("Estimasi jam harus lebih dari nol.")
        if self.repo.get_service_by_name(name):
            raise DuplicateDataError("Nama layanan sudah terdaftar.")
        return self.repo.create_service(
            name=name,
            description=description,
            price_per_kg=Decimal(str(price_per_kg)).quantize(Decimal("0.01")),
            estimated_hours=estimated_hours,
        )

    def update_service(
        self,
        service_id: int,
        name: Optional[str] = None,
        description: Optional[str] = None,
        price_per_kg: Optional[Decimal] = None,
        estimated_hours: Optional[int] = None,
        is_active: Optional[bool] = None,
    ) -> Service:
        service = self.get_service(service_id)
        fields: dict[str, Any] = {}
        if name is not None:
            if len(name.strip()) < 3:
                raise BusinessRuleError("Nama layanan minimal 3 karakter.")
            existing = self.repo.get_service_by_name(name)
            if existing and existing.id != service.id:
                raise DuplicateDataError("Nama layanan sudah terdaftar.")
            fields["name"] = name.strip()
        if description is not None:
            fields["description"] = description.strip()
        if price_per_kg is not None:
            if Decimal(str(price_per_kg)) <= 0:
                raise BusinessRuleError("Harga per kg harus lebih dari nol.")
            fields["price_per_kg"] = Decimal(str(price_per_kg)).quantize(Decimal("0.01"))
        if estimated_hours is not None:
            if estimated_hours <= 0:
                raise BusinessRuleError("Estimasi jam harus lebih dari nol.")
            fields["estimated_hours"] = estimated_hours
        if is_active is not None:
            fields["is_active"] = is_active
        return self.repo.update_service(service, **fields)

    def delete_service(self, service_id: int) -> None:
        service = self.get_service(service_id)
        if service.order_items:
            raise BusinessRuleError(
                "Layanan sudah dipakai pada transaksi; nonaktifkan layanan sebagai gantinya."
            )
        self.repo.delete_service(service)

    # ===================== ORDERS =====================
    def list_orders(
        self,
        search: str = "",
        status: str = "",
        customer_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[Order], int]:
        return self.repo.list_orders(
            search=search, status=status, customer_id=customer_id, page=page, page_size=page_size
        )

    def get_order(self, order_id: int) -> Order:
        order = self.repo.get_order_by_id(order_id)
        if not order:
            raise DataNotFoundError("Pesanan tidak ditemukan.")
        return order

    def get_order_by_token(self, token_str: str) -> Order:
        try:
            parsed = uuid.UUID(token_str)
        except ValueError as exc:
            raise BusinessRuleError("Format token pelacakan UUID tidak valid.") from exc
        order = self.repo.get_order_by_token(parsed)
        if not order:
            raise DataNotFoundError("Pesanan dengan token tersebut tidak ditemukan.")
        return order

    def create_order(
        self,
        customer_id: int,
        service_id: int,
        weight_kg: Decimal,
        created_by_user_id: int,
        notes: str = "",
    ) -> Order:
        order = self.order_processor.create_order(
            customer_id=customer_id,
            service_id=service_id,
            weight_kg=weight_kg,
            created_by_user_id=created_by_user_id,
            notes=notes,
        )
        self._emit_ws_event(
            "Pesanan baru diterima",
            order.order_code,
            order.status,
        )
        return order

    def update_order(
        self,
        order_id: int,
        service_id: Optional[int] = None,
        weight_kg: Optional[Decimal] = None,
        notes: Optional[str] = None,
    ) -> Order:
        order = self.get_order(order_id)
        if order.status != "DITERIMA":
            raise BusinessRuleError(
                "Detail pesanan hanya dapat diubah saat status masih DITERIMA."
            )
        if order.payment is not None:
            raise BusinessRuleError("Pesanan yang sudah dibayar tidak dapat diubah nilainya.")
        current_item = order.items[0] if order.items else None
        target_service_id = service_id if service_id is not None else (current_item.service_id if current_item else 0)
        target_weight = Decimal(str(weight_kg)) if weight_kg is not None else Decimal(str(current_item.weight_kg if current_item else 1))
        if target_weight < Decimal("0.5") or target_weight > Decimal("50"):
            raise BusinessRuleError("Berat cucian harus di antara 0,5 kg hingga 50 kg.")
        service = self.get_service(target_service_id)
        unit_price = Decimal(str(service.price_per_kg)).quantize(Decimal("0.01"))
        subtotal = (unit_price * target_weight).quantize(Decimal("0.01"))
        target_notes = notes if notes is not None else order.notes
        if len(target_notes.strip()) > 200:
            raise BusinessRuleError("Catatan maksimal 200 karakter.")
        return self.repo.update_order_details(
            order=order,
            service_id=service.id,
            weight_kg=target_weight.quantize(Decimal("0.01")),
            unit_price=unit_price,
            subtotal=subtotal,
            notes=target_notes,
        )

    def change_order_status(
        self, order_id: int, new_status: str, changed_by_user_id: int, note: str = ""
    ) -> Order:
        updated = self.order_processor.transition_status(
            order_id=order_id,
            new_status=new_status,
            changed_by_user_id=changed_by_user_id,
            note=note,
        )
        self._emit_ws_event(
            f"Status pesanan {updated.order_code} berubah menjadi {updated.status}",
            updated.order_code,
            updated.status,
        )
        return updated

    def delete_order(self, order_id: int) -> None:
        order = self.get_order(order_id)
        if order.payment is not None:
            raise BusinessRuleError(
                "Pesanan yang sudah dibayar tidak dapat dihapus; gunakan riwayat laporan."
            )
        if order.status not in ("DITERIMA", "DIBATALKAN"):
            raise BusinessRuleError(
                "Hanya pesanan berstatus DITERIMA atau DIBATALKAN yang dapat dihapus."
            )
        self.repo.delete_order(order)

    # ===================== PAYMENTS =====================
    def list_payments(
        self, search: str = "", method: str = "", page: int = 1, page_size: int = 10
    ) -> tuple[list[Payment], int]:
        return self.repo.list_payments(search=search, method=method, page=page, page_size=page_size)

    def get_payment(self, payment_id: int) -> Payment:
        payment = self.repo.get_payment_by_id(payment_id)
        if not payment:
            raise DataNotFoundError("Pembayaran tidak ditemukan.")
        return payment

    def create_payment(
        self,
        order_id: int,
        method: str,
        amount_paid: Decimal,
        processed_by_user_id: int,
        reference_code: Optional[str] = None,
    ) -> Payment:
        payment = self.order_processor.process_payment(
            order_id=order_id,
            method_code=method,
            amount_paid=amount_paid,
            processed_by_user_id=processed_by_user_id,
            reference_code=reference_code,
        )
        order = self.get_order(order_id)
        self._emit_ws_event(
            f"Pembayaran lunas untuk {order.order_code} ({payment.method})",
            order.order_code,
            order.status,
        )
        return payment

    def update_payment(
        self,
        payment_id: int,
        method: Optional[str] = None,
        reference_code: Optional[str] = None,
    ) -> Payment:
        payment = self.get_payment(payment_id)
        fields: dict[str, Any] = {}
        if method is not None:
            method_upper = method.strip().upper()
            if method_upper not in ("TUNAI", "TRANSFER", "EWALLET"):
                raise BusinessRuleError("Metode pembayaran tidak valid.")
            fields["method"] = method_upper
        if reference_code is not None:
            fields["reference_code"] = reference_code.strip()[:64]
        return self.repo.update_payment(payment, **fields)

    def delete_payment(self, payment_id: int) -> None:
        payment = self.get_payment(payment_id)
        if payment.order.status == "SELESAI":
            raise BusinessRuleError(
                "Pembayaran untuk pesanan yang sudah SELESAI tidak dapat dihapus."
            )
        self.repo.delete_payment(payment)

    # ===================== REVIEWS =====================
    def validate_review_allowed(self, order: Order) -> None:
        if order.status != "SELESAI":
            raise BusinessRuleError("Ulasan hanya dapat dikirim setelah pesanan berstatus SELESAI.")
        if order.review is not None:
            raise DuplicateDataError("Ulasan untuk pesanan ini sudah pernah dikirim.")

    def save_review_with_ai_result(
        self,
        order: Order,
        rating: int,
        comment: str,
        reviewer_name: str,
        grade: str,
        similarity_score: float,
        notes: str,
        evaluator_name: str,
        source: str,
        attempts: int,
    ) -> Review:
        return self.repo.create_review_with_evaluation(
            order_id=order.id,
            rating=rating,
            comment=comment,
            reviewer_name=reviewer_name,
            grade=grade,
            similarity_score=similarity_score,
            notes=notes,
            evaluator_name=evaluator_name,
            source=source,
            attempts=attempts,
        )

    # ===================== DASHBOARD, PUBLIC & REPORTS =====================
    def get_dashboard_summary(self) -> dict[str, Any]:
        counts = self.repo.get_status_counts()
        status_list = self.report_generator.generate_status_summary()
        return {
            "today_orders": self.repo.get_today_order_count(),
            "total_customers": self.repo.count_customers(),
            "total_revenue": float(self.repo.get_total_revenue()),
            "active_orders": sum(
                v for k, v in counts.items() if k not in ("SELESAI", "DIBATALKAN")
            ),
            "status_summary": status_list,
            "daily_revenue_7d": self.repo.get_daily_revenue_last_n_days(7),
            "top_services": self.report_generator.generate_top_services_report(limit=5),
        }

    def get_public_summary(self) -> dict[str, Any]:
        """Ringkasan publik tanpa data pribadi (aman untuk /csr, /ssr, dan WebSocket)."""
        services, _ = self.repo.list_services(active_only=True, page=1, page_size=50)
        status_list = self.report_generator.generate_status_summary()
        total_active = sum(
            item["count"] for item in status_list if item["status"] not in ("SELESAI", "DIBATALKAN")
        )
        return {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "source": "database",
            "active_queue_count": total_active,
            "queue_by_status": status_list,
            "services": [
                {
                    "id": svc.id,
                    "name": svc.name,
                    "description": svc.description,
                    "price_per_kg": float(svc.price_per_kg),
                    "estimated_hours": svc.estimated_hours,
                }
                for svc in services
            ],
        }

    def get_reports(
        self, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> dict[str, Any]:
        return {
            "revenue": self.report_generator.generate_revenue_report(start_date, end_date),
            "top_services": self.report_generator.generate_top_services_report(limit=10),
            "status_summary": self.report_generator.generate_status_summary(),
        }

    def export_revenue_csv(
        self, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> str:
        report = self.report_generator.generate_revenue_report(start_date, end_date)
        return self.data_exporter.export_csv(
            rows=report["daily_items"],
            headers=["date", "total_orders", "revenue"],
        )

    def export_services_csv(self) -> str:
        rows = self.report_generator.generate_top_services_report(limit=50)
        return self.data_exporter.export_csv(
            rows=rows,
            headers=["service_name", "total_orders", "total_weight_kg", "total_revenue"],
        )

    def _emit_ws_event(self, message: str, order_code: str, status: str) -> None:
        """Kirim event perubahan status ke server WebSocket (jika mati, transaksi tetap sukses)."""
        if self._ws_publisher is None:
            return
        try:
            self._ws_publisher(
                {
                    "sender": "Sistem LaundryKu",
                    "message": message,
                    "order_code": order_code,
                    "status": status,
                }
            )
        except Exception:
            pass
