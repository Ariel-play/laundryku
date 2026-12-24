"""Skrip seed data contoh idempoten untuk LaundryKu."""

from decimal import Decimal
import uuid

from sqlalchemy.orm import Session

from backend.api.security import hash_password
from backend.data_access.database import SessionLocal
from backend.data_access.repository import LaundryRepository
from backend.models.entities import Order, OrderStatusHistory


def seed_database(db: Session) -> dict[str, int]:
    """Mengisi data awal contoh tanpa menduplikasi jika dijalankan ulang."""
    repo = LaundryRepository(db)
    summary = {"users": 0, "services": 0, "customers": 0, "orders": 0}

    # 1. Akun staf demo (password di-hash dengan bcrypt)
    demo_users = [
        ("Admin LaundryKu", "admin", "admin@laundryku.id", "Admin123!", "ADMIN"),
        ("Kasir Operasional", "kasir", "kasir@laundryku.id", "Kasir123!", "KASIR"),
    ]
    for full_name, username, email, raw_pw, role in demo_users:
        if not repo.get_user_by_username(username):
            repo.create_user(full_name, username, email, hash_password(raw_pw), role)
            summary["users"] += 1

    admin = repo.get_user_by_username("admin")
    kasir = repo.get_user_by_username("kasir")
    assert admin and kasir

    # 2. Katalog layanan laundry
    demo_services = [
        ("Cuci Kering Lipat", "Cuci bersih, pengeringan mesin, dan lipat rapi.", Decimal("7000.00"), 24),
        ("Cuci Komplit", "Cuci, kering, setrika uap, parfum, dan lipat rapi.", Decimal("9000.00"), 24),
        ("Cuci Express 6 Jam", "Layanan prioritas cepat selesai dalam 6 jam.", Decimal("15000.00"), 6),
        ("Setrika Uap Saja", "Penyetrikaan uap halus untuk pakaian siap pakai.", Decimal("6000.00"), 12),
        ("Cuci Bed Cover & Selimut", "Perawatan khusus kain tebal agar bersih dan wangi.", Decimal("20000.00"), 48),
    ]
    services = {}
    for name, desc, price, hours in demo_services:
        existing = repo.get_service_by_name(name)
        if not existing:
            existing = repo.create_service(name, desc, price, hours)
            summary["services"] += 1
        services[name] = existing

    # 3. Data pelanggan contoh
    demo_customers = [
        ("Budi Santoso", "081234567801", "Jl. Merdeka No. 12, Jakarta"),
        ("Siti Rahmawati", "081234567802", "Jl. Melati No. 4, Bandung"),
        ("Andi Pratama", "081234567803", "Jl. Diponegoro No. 28, Surabaya"),
        ("Dewi Lestari", "081234567804", "Jl. Ahmad Yani No. 15, Yogyakarta"),
        ("Rizky Saputra", "081234567805", "Jl. Sudirman No. 9, Makassar"),
        ("Nadia Putri", "081234567806", "Jl. Gatot Subroto No. 31, Semarang"),
    ]
    customers = {}
    for name, phone, address in demo_customers:
        existing = repo.get_customer_by_phone(phone)
        if not existing:
            existing = repo.create_customer(name, phone, address)
            summary["customers"] += 1
        customers[phone] = existing

    # 4. Pesanan contoh (hanya dibuat jika tabel orders masih kosong)
    _, existing_orders = repo.list_orders(page=1, page_size=1)
    if existing_orders == 0:
        sample_specs = [
            ("LDY-DEMO-0001", "081234567801", "Cuci Komplit", Decimal("4.00"), "SELESAI", "TUNAI", True, "Baju bersih, wangi, rapi, dan pelayanan ramah!"),
            ("LDY-DEMO-0002", "081234567802", "Cuci Express 6 Jam", Decimal("2.50"), "SELESAI", "EWALLET", True, "Proses cepat dan hasil sangat bersih."),
            ("LDY-DEMO-0003", "081234567803", "Cuci Kering Lipat", Decimal("5.00"), "SIAP_DIAMBIL", "TRANSFER", False, ""),
            ("LDY-DEMO-0004", "081234567804", "Setrika Uap Saja", Decimal("3.00"), "DISETRIKA", None, False, ""),
            ("LDY-DEMO-0005", "081234567805", "Cuci Bed Cover & Selimut", Decimal("3.50"), "DICUCI", None, False, ""),
            ("LDY-DEMO-0006", "081234567806", "Cuci Komplit", Decimal("2.00"), "DITERIMA", None, False, ""),
        ]
        flow = ["DITERIMA", "DICUCI", "DIKERINGKAN", "DISETRIKA", "SIAP_DIAMBIL", "SELESAI"]

        for code, phone, svc_name, weight, target_status, pay_method, with_review, comment in sample_specs:
            cust = customers[phone]
            svc = services[svc_name]
            subtotal = (Decimal(str(svc.price_per_kg)) * weight).quantize(Decimal("0.01"))
            order = repo.create_order_with_item(
                customer_id=cust.id,
                created_by_user_id=kasir.id,
                service_id=svc.id,
                weight_kg=weight,
                unit_price=Decimal(str(svc.price_per_kg)),
                subtotal=subtotal,
                notes=f"Pesanan contoh {svc_name}",
                order_code=code,
            )
            # Berikan UUID tetap khusus LDY-DEMO-0001 agar mudah diuji di dokumentasi
            if code == "LDY-DEMO-0001":
                order.tracking_token = uuid.UUID("11111111-1111-4111-8111-111111111111")
                db.commit()

            # Catat pembayaran jika sudah lunas
            if pay_method:
                repo.create_payment(
                    order_id=order.id,
                    processed_by_user_id=kasir.id,
                    method=pay_method,
                    amount_due=subtotal,
                    amount_paid=subtotal,
                    change_amount=Decimal("0.00"),
                    reference_code=f"REF-{code}" if pay_method != "TUNAI" else None,
                )

            # Gerakkan status secara berurutan agar riwayat akurat
            target_idx = flow.index(target_status)
            for idx in range(1, target_idx + 1):
                prev_st = flow[idx - 1]
                next_st = flow[idx]
                order.status = next_st
                db.add(
                    OrderStatusHistory(
                        order_id=order.id,
                        changed_by_user_id=kasir.id,
                        from_status=prev_st,
                        to_status=next_st,
                        note=f"Berpindah ke tahap {next_st}",
                    )
                )
            db.commit()

            if with_review:
                repo.create_review_with_evaluation(
                    order_id=order.id,
                    rating=5,
                    comment=comment,
                    reviewer_name=cust.name,
                    grade="A",
                    similarity_score=0.80 if "ramah" in comment else 0.40,
                    notes="Ulasan positif sesuai indikator kualitas layanan LaundryKu.",
                    evaluator_name="MockAIEvaluator",
                    source="primary",
                    attempts=1,
                )
            summary["orders"] += 1

    return summary


if __name__ == "__main__":
    session = SessionLocal()
    try:
        result = seed_database(session)
        print("Seed selesai:", result)
    finally:
        session.close()
