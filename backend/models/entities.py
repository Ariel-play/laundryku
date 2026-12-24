"""Definisi 10 tabel relasional LaundryKu memakai SQLAlchemy 2."""

from datetime import datetime, timezone
from decimal import Decimal
import uuid

from sqlalchemy import (
    Boolean,
    CHAR,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.data_access.database import Base

# Konstanta domain agar dipakai konsisten antara model, business logic, dan schema
ORDER_STATUSES = (
    "DITERIMA",
    "DICUCI",
    "DIKERINGKAN",
    "DISETRIKA",
    "SIAP_DIAMBIL",
    "SELESAI",
    "DIBATALKAN",
)
ORDER_STATUS_FLOW = (
    "DITERIMA",
    "DICUCI",
    "DIKERINGKAN",
    "DISETRIKA",
    "SIAP_DIAMBIL",
    "SELESAI",
)
USER_ROLES = ("ADMIN", "KASIR")
PAYMENT_METHODS = ("TUNAI", "TRANSFER", "EWALLET")
PAYMENT_STATUSES = ("LUNAS", "GAGAL")
EVALUATION_GRADES = ("A", "B", "C", "D")
EVALUATION_SOURCES = ("primary", "fallback")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Akun staf internal (Admin atau Kasir)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('ADMIN', 'KASIR')", name="ck_users_role"),
        CheckConstraint("length(trim(full_name)) >= 3", name="ck_users_full_name_len"),
        CheckConstraint("length(trim(username)) >= 3", name="ck_users_username_len"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="KASIR")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    created_orders: Mapped[list["Order"]] = relationship(back_populates="created_by")
    processed_payments: Mapped[list["Payment"]] = relationship(back_populates="processed_by")
    status_changes: Mapped[list["OrderStatusHistory"]] = relationship(back_populates="changed_by")
    audit_logs: Mapped[list["AuditLog"]] = relationship(back_populates="user")


class Customer(Base):
    """Data pelanggan laundry."""

    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint("length(trim(name)) >= 3", name="ck_customers_name_len"),
        CheckConstraint("length(phone) >= 10 AND length(phone) <= 13", name="ck_customers_phone_len"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(13), unique=True, nullable=False, index=True)
    address: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    orders: Mapped[list["Order"]] = relationship(back_populates="customer")


class Service(Base):
    """Jenis layanan laundry beserta tarif per kg."""

    __tablename__ = "services"
    __table_args__ = (
        CheckConstraint("length(trim(name)) >= 3", name="ck_services_name_len"),
        CheckConstraint("price_per_kg > 0", name="ck_services_price_positive"),
        CheckConstraint("estimated_hours > 0", name="ck_services_hours_positive"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    price_per_kg: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=24)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    order_items: Mapped[list["OrderItem"]] = relationship(back_populates="service")


class Order(Base):
    """Pesanan laundry utama yang memiliki token pelacakan UUID unik."""

    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(
            "status IN ('DITERIMA','DICUCI','DIKERINGKAN','DISETRIKA','SIAP_DIAMBIL','SELESAI','DIBATALKAN')",
            name="ck_orders_status",
        ),
        CheckConstraint("total_price >= 0", name="ck_orders_total_nonneg"),
        Index("ix_orders_status_created_at", "status", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    tracking_token: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), unique=True, nullable=False, default=uuid.uuid4, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    created_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DITERIMA", index=True)
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    notes: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    customer: Mapped["Customer"] = relationship(back_populates="orders")
    created_by: Mapped["User"] = relationship(back_populates="created_orders")
    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    payment: Mapped["Payment | None"] = relationship(back_populates="order", uselist=False)
    status_history: Mapped[list["OrderStatusHistory"]] = relationship(
        back_populates="order", cascade="all, delete-orphan", order_by="OrderStatusHistory.changed_at"
    )
    review: Mapped["Review | None"] = relationship(
        back_populates="order", uselist=False, cascade="all, delete-orphan"
    )


class OrderItem(Base):
    """Detail layanan per pesanan (menyimpan snapshot harga saat transaksi)."""

    __tablename__ = "order_items"
    __table_args__ = (
        CheckConstraint("weight_kg >= 0.5 AND weight_kg <= 50", name="ck_order_items_weight_range"),
        CheckConstraint("unit_price > 0", name="ck_order_items_unit_price_pos"),
        CheckConstraint("subtotal > 0", name="ck_order_items_subtotal_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id", ondelete="RESTRICT"), nullable=False, index=True)
    weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    order: Mapped["Order"] = relationship(back_populates="items")
    service: Mapped["Service"] = relationship(back_populates="order_items")


class Payment(Base):
    """Catatan pembayaran (relasi 1-to-1 ke pesanan untuk mencegah bayar ganda)."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("method IN ('TUNAI', 'TRANSFER', 'EWALLET')", name="ck_payments_method"),
        CheckConstraint("status IN ('LUNAS', 'GAGAL')", name="ck_payments_status"),
        CheckConstraint("amount_due >= 0", name="ck_payments_due_nonneg"),
        CheckConstraint("amount_paid >= amount_due", name="ck_payments_paid_gte_due"),
        CheckConstraint("change_amount >= 0", name="ck_payments_change_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="RESTRICT"), unique=True, nullable=False, index=True
    )
    processed_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    method: Mapped[str] = mapped_column(String(20), nullable=False)
    amount_due: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    change_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="LUNAS")
    reference_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    order: Mapped["Order"] = relationship(back_populates="payment")
    processed_by: Mapped["User"] = relationship(back_populates="processed_payments")


class OrderStatusHistory(Base):
    """Riwayat perubahan status pesanan untuk pelacakan kronologis."""

    __tablename__ = "order_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True)
    changed_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    from_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    note: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)

    order: Mapped["Order"] = relationship(back_populates="status_history")
    changed_by: Mapped["User | None"] = relationship(back_populates="status_changes")


class Review(Base):
    """Ulasan pelanggan (maksimal satu ulasan untuk setiap pesanan SELESAI)."""

    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="ck_reviews_rating_range"),
        CheckConstraint("length(trim(comment)) >= 3", name="ck_reviews_comment_len"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    reviewer_name: Mapped[str] = mapped_column(String(100), nullable=False, default="Pelanggan")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    order: Mapped["Order"] = relationship(back_populates="review")
    evaluation: Mapped["AIEvaluation | None"] = relationship(
        back_populates="review", uselist=False, cascade="all, delete-orphan"
    )


class AIEvaluation(Base):
    """Hasil evaluasi AI (simulasi/fallback) terhadap ulasan pelanggan."""

    __tablename__ = "ai_evaluations"
    __table_args__ = (
        CheckConstraint("grade IN ('A', 'B', 'C', 'D')", name="ck_ai_eval_grade"),
        CheckConstraint("similarity_score >= 0.0 AND similarity_score <= 1.0", name="ck_ai_eval_score"),
        CheckConstraint("source IN ('primary', 'fallback')", name="ck_ai_eval_source"),
        CheckConstraint("attempts >= 1", name="ck_ai_eval_attempts"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    grade: Mapped[str] = mapped_column(CHAR(1), nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False)
    evaluator_name: Mapped[str] = mapped_column(String(64), nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="primary")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    review: Mapped["Review"] = relationship(back_populates="evaluation")


class AuditLog(Base):
    """Riwayat audit log permanen (tanpa password atau token pelacakan)."""

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_status_created", "status_code", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ip_address: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    endpoint: Mapped[str] = mapped_column(String(255), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False, default="GET")
    status_code: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    detail: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)

    user: Mapped["User | None"] = relationship(back_populates="audit_logs")
