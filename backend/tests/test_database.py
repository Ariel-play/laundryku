"""Pengujian lapisan database: CRUD, FK constraint, check constraint, tidak ditemukan, dan data tidak valid."""

from decimal import Decimal
import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from backend.data_access.repository import LaundryRepository
from backend.models import AuditLog, Customer, Order, Service, User


def test_customer_crud_and_unique_phone(db_session) -> None:
    repo = LaundryRepository(db_session)
    created = repo.create_customer("Budi Santoso", "081234567890", "Jl. Merdeka 1")
    assert created.id is not None

    fetched = repo.get_customer_by_id(created.id)
    assert fetched is not None
    assert fetched.name == "Budi Santoso"

    updated = repo.update_customer(fetched, name="Budi Setiawan")
    assert updated.name == "Budi Setiawan"

    # Duplikat nomor HP ditolak oleh UNIQUE constraint database
    with pytest.raises(IntegrityError):
        repo.create_customer("Andi Wijaya", "081234567890", "Jl. Sudirman 2")
    db_session.rollback()

    repo.delete_customer(updated)
    assert repo.get_customer_by_id(created.id) is None


def test_data_not_found_returns_none(db_session) -> None:
    repo = LaundryRepository(db_session)
    assert repo.get_customer_by_id(99999) is None
    assert repo.get_order_by_id(99999) is None
    assert repo.get_order_by_token(uuid.uuid4()) is None


def test_order_foreign_key_validation(db_session) -> None:
    """Order gagal disimpan jika customer_id / user_id tidak ada (FK constraint)."""
    invalid_order = Order(
        order_code="LDY-FK-TEST-01",
        tracking_token=uuid.uuid4(),
        customer_id=99999,
        created_by_user_id=99999,
        status="DITERIMA",
        total_price=Decimal("10000.00"),
    )
    db_session.add(invalid_order)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_invalid_check_constraints_rejected(db_session) -> None:
    """Nama < 3 karakter atau harga <= 0 ditolak oleh CHECK constraint database."""
    bad_customer = Customer(name="Al", phone="081299998888", address="Test")
    db_session.add(bad_customer)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    bad_service = Service(name="Cuci Kilat", description="", price_per_kg=Decimal("0"), estimated_hours=6)
    db_session.add(bad_service)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_full_order_payment_review_and_audit_flow(db_session) -> None:
    repo = LaundryRepository(db_session)
    user = repo.create_user("Admin Uji", "admin_uji", "admin_uji@laundryku.id", "hashed_pw", "ADMIN")
    customer = repo.create_customer("Siti Aminah", "082111222333", "Jl. Mawar 10")
    service = repo.create_service("Cuci Komplit", "Cuci + kering + setrika", Decimal("8000.00"), 24)

    order = repo.create_order_with_item(
        customer_id=customer.id,
        created_by_user_id=user.id,
        service_id=service.id,
        weight_kg=Decimal("3.00"),
        unit_price=service.price_per_kg,
        subtotal=Decimal("24000.00"),
        notes="Pisahkan baju putih",
    )
    assert order.tracking_token is not None
    assert len(order.items) == 1
    assert len(order.status_history) == 1

    payment = repo.create_payment(
        order_id=order.id,
        processed_by_user_id=user.id,
        method="TUNAI",
        amount_due=Decimal("24000.00"),
        amount_paid=Decimal("30000.00"),
        change_amount=Decimal("6000.00"),
    )
    assert payment.status == "LUNAS"

    review = repo.create_review_with_evaluation(
        order_id=order.id,
        rating=5,
        comment="Cucian bersih, wangi, rapi, dan cepat sekali.",
        reviewer_name=customer.name,
        grade="A",
        similarity_score=0.8,
        notes="Pelayanan sangat baik",
        evaluator_name="MockAIEvaluator",
        source="primary",
        attempts=1,
    )
    assert review.evaluation is not None
    assert review.evaluation.grade == "A"

    log = repo.save_audit_log(
        {
            "ip_address": "127.0.0.1",
            "endpoint": "/api/public/track/[REDACTED]",
            "method": "GET",
            "status_code": 200,
            "user_id": user.id,
            "action": "GET /api/public/track/[REDACTED]",
            "detail": "HTTP 200",
        }
    )
    assert isinstance(log, AuditLog)
    assert repo.list_audit_logs()[1] == 1
